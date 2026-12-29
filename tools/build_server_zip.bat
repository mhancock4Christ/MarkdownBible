@echo off
setlocal EnableExtensions

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
pushd "%ROOT%" || exit /b 1

set "PYTHON=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" "packaging\build_server_zip.py"
if errorlevel 1 (
    echo Server deployment ZIP build failed.
    popd
    exit /b 1
)

popd
exit /b 0
