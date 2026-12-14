@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo First run: double-click Setup BluffCheck.cmd to create your local environment.
  pause
  exit /b 1
)
echo Starting BluffCheck - local workspace at http://127.0.0.1:8765/
echo Keep this window open. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -m bluffcheck.cli web --open
pause
