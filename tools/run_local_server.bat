@echo off
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "PYTHON="

if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PYTHON=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined PYTHON if exist "%ROOT%\.venv\Scripts\python.exe" set "PYTHON=%ROOT%\.venv\Scripts\python.exe"
if not defined PYTHON (
    where python >nul 2>nul
    if not errorlevel 1 set "PYTHON=python"
)

if not defined PYTHON (
    echo Python was not found. Create or activate a Python environment first.
    pause
    exit /b 1
)

"%PYTHON%" -m uvicorn --version >nul 2>nul
if errorlevel 1 (
    echo Uvicorn is not installed for: %PYTHON%
    echo Install the app dependencies with:
    echo   "%PYTHON%" -m pip install -r "%ROOT%\config\requirements.txt"
    pause
    exit /b 1
)

set "APP_URL=http://127.0.0.1:8000/"

echo Starting the development server from:
echo   %ROOT%
echo The browser will open when the server is ready.
start "Bible Study App - Local Server" /D "%ROOT%" "%PYTHON%" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

powershell -NoProfile -Command "$url = '%APP_URL%'; $deadline = (Get-Date).AddSeconds(45); do { try { $null = Invoke-WebRequest -UseBasicParsing -Uri ($url + 'docs') -TimeoutSec 2; Start-Process $url; exit 0 } catch { Start-Sleep -Milliseconds 500 } } while ((Get-Date) -lt $deadline); Write-Error 'The local server did not become ready within 45 seconds. Check its terminal window for errors.'; exit 1"
if errorlevel 1 (
    echo The server did not become ready. See the server terminal window for details.
    pause
    exit /b 1
)

echo Opened %APP_URL% in your default browser.
exit /b 0
