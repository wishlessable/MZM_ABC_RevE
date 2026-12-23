@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "C:\Python39\python.exe" (
  "C:\Python39\python.exe" -X utf8 -B -u rerun_d.py %*
) else (
  python -X utf8 -B -u rerun_d.py %*
)
if errorlevel 1 echo Simulation or check failed. Review the messages above.
pause
