@echo off
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0test-steering.ps1"
set "steering_exit=%errorlevel%"
echo.
pause
exit /b %steering_exit%
