@echo off
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
pushd "%ROOT%" || exit /b 1

set "PYTHON=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo PyInstaller was not found for "%PYTHON%".
    echo Create or activate the project virtual environment and install packaging\requirements.txt.
    popd
    exit /b 1
)

set "BUILD_ROOT=%ROOT%\build"
set "DIST_ROOT=%ROOT%\dist\MarkdownBible-Portable"
set "BUNDLE=%DIST_ROOT%\Windows-Bundle"
set "ARCHIVE=%DIST_ROOT%\Windows-Bundle.zip"
set "LEGACY_BUNDLE=%DIST_ROOT%\MarkdownBible-Portable"
set "LEGACY_ARCHIVE=%DIST_ROOT%\MarkdownBible-Portable.zip"

rem Remove all known stale PyInstaller intermediate folders from earlier builds.
if exist "%BUILD_ROOT%" rmdir /s /q "%BUILD_ROOT%"
if exist "%BUNDLE%" rmdir /s /q "%BUNDLE%"
if exist "%ARCHIVE%" del /q "%ARCHIVE%"
if exist "%LEGACY_BUNDLE%" rmdir /s /q "%LEGACY_BUNDLE%"
if exist "%LEGACY_ARCHIVE%" del /q "%LEGACY_ARCHIVE%"
mkdir "%BUNDLE%" || goto :failed

"%PYTHON%" -m PyInstaller --noconfirm --clean --onefile --noconsole --name BibleStudyApp --icon "app\assets\icon.ico" --collect-all uvicorn --collect-all fastapi --collect-all starlette --collect-all pydantic --collect-all jinja2 --collect-all multipart --collect-all docx --collect-all openpyxl --distpath "%BUNDLE%" --workpath "%BUILD_ROOT%\windows-portable" --specpath "%BUILD_ROOT%\windows-portable" "packaging\win_server_launcher.py"
if errorlevel 1 goto :failed

mkdir "%BUNDLE%\app_files" || goto :failed
robocopy "%ROOT%\app" "%BUNDLE%\app_files\app" /E /XD __pycache__ /XF *.pyc
if errorlevel 8 goto :failed

mkdir "%BUNDLE%\config" || goto :failed
mkdir "%BUNDLE%\docs" || goto :failed
mkdir "%BUNDLE%\scripts" || goto :failed
copy /Y "config\requirements.txt" "%BUNDLE%\config\requirements.txt" >nul || goto :failed
robocopy "%ROOT%\docs" "%BUNDLE%\docs" /E /XD __pycache__ /XF *.pyc
if errorlevel 8 goto :failed
copy /Y "packaging\run_app.bat" "%BUNDLE%\scripts\run_app.bat" >nul || goto :failed

powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -LiteralPath '%BUNDLE%' -DestinationPath '%ARCHIVE%' -Force"
if errorlevel 1 goto :failed

if exist "%BUILD_ROOT%" rmdir /s /q "%BUILD_ROOT%"
echo Portable Windows build created:
echo   %BUNDLE%\BibleStudyApp.exe
echo   %ARCHIVE%
popd
exit /b 0

:failed
echo Windows portable build failed; removing partial output and intermediate build files.
if exist "%BUILD_ROOT%" rmdir /s /q "%BUILD_ROOT%"
if exist "%BUNDLE%" rmdir /s /q "%BUNDLE%"
if exist "%ARCHIVE%" del /q "%ARCHIVE%"
popd
exit /b 1
