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
            elseif ($rawPath -eq "/api/files") {
                $storageDir = Join-Path $baseDir "storage_files"
                $fileList = @()
                if (Test-Path $storageDir) {
                    $fileList = Get-ChildItem -Path $storageDir -File | Select-Object -ExpandProperty Name
                }
                $cfgPath = Join-Path $baseDir "config.json"
                $cfgJson = $null
                if (Test-Path $cfgPath) {
                    $cfgJson = Get-Content -Raw $cfgPath | ConvertFrom-Json
                }
                $payloadObj = @{ files = $fileList; config = $cfgJson }
                $jsonStr = $payloadObj | ConvertTo-Json -Depth 6
                $bytes = [System.Text.Encoding]::UTF8.GetBytes($jsonStr)
                $response.ContentType = "application/json; charset=utf-8"
                $response.ContentLength64 = $bytes.Length
                $response.OutputStream.Write($bytes, 0, $bytes.Length)
            }
            elseif ($rawPath.StartsWith("/storage_files/")) {
                $encodedName = $rawPath.Substring(15)
                $fileName = [System.Uri]::UnescapeDataString($encodedName)
                $filePath = Join-Path (Join-Path $baseDir "storage_files") $fileName
                if (Test-Path $filePath) {
                    $bytes = [System.IO.File]::ReadAllBytes($filePath)
                    $ext = [System.IO.Path]::GetExtension($filePath).ToLower()
                    if ($ext -eq ".pdf") {
                        $response.ContentType = "application/pdf"
                    } else {
                        $response.ContentType = "text/plain; charset=utf-8"
                    }
                    $response.AddHeader("Content-Disposition", "inline; filename=`"$fileName`"")
                    $response.ContentLength64 = $bytes.Length
                    $response.OutputStream.Write($bytes, 0, $bytes.Length)
                } else {
                    $response.StatusCode = 404
                }
            }
            elseif ($rawPath -eq "/api/config" -and $request.HttpMethod -eq "POST") {
                $reader = New-Object System.IO.StreamReader($request.InputStream, $request.ContentEncoding)
                $body = $reader.ReadToEnd()
                $newOpt = $body | ConvertFrom-Json
                $cfgPath = Join-Path $baseDir "config.json"
                if (Test-Path $cfgPath) {
                    $cfg = Get-Content -Raw $cfgPath | ConvertFrom-Json
                    if ($newOpt.level -and $newOpt.code -and $newOpt.name) {
                        $lvl = $newOpt.level
                        $code = $newOpt.code
                        $name = $newOpt.name
                        if (-not $cfg.levels.$lvl) {
                            $cfg.levels | Add-Member -MemberType NoteProperty -Name $lvl -Value ([pscustomobject]@{ name = $lvl; options = [pscustomobject]@{} })
                        }
                        if (-not $cfg.levels.$lvl.options.$code) {
                            $cfg.levels.$lvl.options | Add-Member -MemberType NoteProperty -Name $code -Value $name -Force
                        } else {
                            $cfg.levels.$lvl.options.$code = $name
                        }
                        $cfg | ConvertTo-Json -Depth 6 | Set-Content -Path $cfgPath -Encoding UTF8
                    }
                }
                $resBytes = [System.Text.Encoding]::UTF8.GetBytes('{"success":true}')
                $response.ContentType = "application/json"
                $response.ContentLength64 = $resBytes.Length
                $response.OutputStream.Write($resBytes, 0, $resBytes.Length)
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
