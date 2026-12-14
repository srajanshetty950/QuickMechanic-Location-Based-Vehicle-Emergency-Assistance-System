@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_three_roles.ps1"
if errorlevel 1 (
  echo.
  echo Launcher stopped with an error. Read the message above, then press any key.
  pause >nul
)
endlocal
