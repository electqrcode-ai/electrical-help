$port = 8085
$url = "http://localhost:$port/"
$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
if (-not $baseDir) { $baseDir = Get-Location }

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add($url)
$listener.Start()

Write-Host "==========================================================" -ForegroundColor Green
Write-Host " E&I Helpline - Local Browser Simulator Server Running! " -ForegroundColor Yellow
Write-Host " URL: $url" -ForegroundColor Cyan
Write-Host " Folder: $baseDir\storage_files" -ForegroundColor White
Write-Host " Press Ctrl+C in this PowerShell window to stop." -ForegroundColor Gray
Write-Host "==========================================================" -ForegroundColor Green

try {
    while ($listener.IsListening) {
        $context = $listener.GetContext()
        $request = $context.Request
        $response = $context.Response

        try {
            $rawPath = $request.Url.LocalPath

            if ($rawPath -eq "/" -or $rawPath -eq "/index.html") {
                $htmlPath = Join-Path $baseDir "index.html"
                $content = [System.IO.File]::ReadAllBytes($htmlPath)
                $response.ContentType = "text/html; charset=utf-8"
                $response.ContentLength64 = $content.Length
                $response.OutputStream.Write($content, 0, $content.Length)
            }
            elseif ($rawPath -eq "/api/files" -and $request.HttpMethod -eq "GET") {
                $storageDir = Join-Path $baseDir "storage_files"
                $fileList = @()
                if (Test-Path $storageDir) {
                    $fileList = Get-ChildItem -Path $storageDir -File | Where-Object {
                        $_.Extension.ToLowerInvariant() -in @(".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xlsx", ".xls", ".txt", ".mp4")
                    } | Select-Object -ExpandProperty Name
                }
                $configPath = Join-Path $baseDir "config.json"
                $appConfig = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
                $searchOptions = @($appConfig.search_options | ForEach-Object {
                    $optionNumber = [int]$_.idx + 1
                    @{
                        idx = [int]$_.idx
                        name = "$optionNumber. $($_.name)"
                        icon = $_.icon
                        cardClass = $_.card_class
                    }
                })
                $payloadObj = @{
                    files = $fileList
                    source = "local"
                    pageSize = [int]$appConfig.page_size
                    searchOptions = $searchOptions
                }
                $jsonStr = $payloadObj | ConvertTo-Json -Depth 6
                $bytes = [System.Text.Encoding]::UTF8.GetBytes($jsonStr)
                $response.ContentType = "application/json; charset=utf-8"
                $response.ContentLength64 = $bytes.Length
                $response.OutputStream.Write($bytes, 0, $bytes.Length)
            }
            elseif ($rawPath.StartsWith("/storage_files/")) {
                $encodedName = $rawPath.Substring(15)
                $fileName = [System.Uri]::UnescapeDataString($encodedName)
                $storageDir = [System.IO.Path]::GetFullPath((Join-Path $baseDir "storage_files"))
                $filePath = [System.IO.Path]::GetFullPath((Join-Path $storageDir $fileName))
                $allowedExtensions = @(".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx", ".xlsx", ".xls", ".txt", ".mp4")
                $storagePrefix = $storageDir.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
                $insideStorage = $filePath.StartsWith($storagePrefix, [System.StringComparison]::OrdinalIgnoreCase)
                if ($insideStorage -and [System.IO.Path]::GetExtension($filePath).ToLowerInvariant() -in $allowedExtensions -and (Test-Path -LiteralPath $filePath -PathType Leaf)) {
                    $bytes = [System.IO.File]::ReadAllBytes($filePath)
                    $ext = [System.IO.Path]::GetExtension($filePath).ToLower()
                    $contentTypes = @{
                        ".pdf" = "application/pdf"; ".png" = "image/png"; ".jpg" = "image/jpeg"; ".jpeg" = "image/jpeg"
                        ".doc" = "application/msword"; ".docx" = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                        ".xls" = "application/vnd.ms-excel"; ".xlsx" = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        ".txt" = "text/plain; charset=utf-8"; ".mp4" = "video/mp4"
                    }
                    $response.ContentType = $contentTypes[$ext]
                    $response.AddHeader("X-Content-Type-Options", "nosniff")
                    $response.AddHeader("Content-Disposition", "inline; filename=`"$fileName`"")
                    $response.ContentLength64 = $bytes.Length
                    $response.OutputStream.Write($bytes, 0, $bytes.Length)
                } else {
                    $response.StatusCode = 404
                }
            }
            else {
                $response.StatusCode = 404
            }
        }
        catch {
            $response.StatusCode = 500
        }
        finally {
            $response.Close()
        }
    }
}
finally {
    $listener.Stop()
}
