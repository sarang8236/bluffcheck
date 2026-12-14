@echo off
setlocal
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
if exist ".venv\Scripts\python.exe" goto install
where uv >nul 2>nul
if errorlevel 1 goto python
uv venv --python 3.12
if errorlevel 1 goto failed
goto install
:python
where py >nul 2>nul
if errorlevel 1 goto missing
py -3.12 -m venv .venv
if errorlevel 1 goto missing
:install
where uv >nul 2>nul
if errorlevel 1 goto pip
uv pip install --python ".venv\Scripts\python.exe" -e .
if errorlevel 1 goto failed
goto done
:pip
".venv\Scripts\python.exe" -m pip install -e .
if errorlevel 1 goto failed
:done
echo Setup finished. Double-click Start BluffCheck.cmd to open the dashboard.
pause
exit /b 0
:missing
echo Install Python 3.12 or uv first, then run setup again.
pause
exit /b 1
:failed
echo Setup failed. Review the error above and retry.
pause
exit /b 1
