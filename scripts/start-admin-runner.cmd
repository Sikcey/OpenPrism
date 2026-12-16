@echo off
net session >nul 2>&1
if errorlevel 1 (
  echo Right-click this file and choose Run as administrator.
  pause
  exit /b 1
)
start "" /b powershell.exe -NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "%~dp0admin-runner.ps1"
