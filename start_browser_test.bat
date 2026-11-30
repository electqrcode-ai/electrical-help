@echo off
title E&I Helpline - Browser Testing Server
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0start_test_server.ps1"
pause
