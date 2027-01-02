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
set "DIST_ROOT=%ROOT%\dist\Windows-Executables"
set "SERVER_DIR=%DIST_ROOT%\Server"
set "LOCAL_DIR=%DIST_ROOT%\Local"

rem Remove all known stale PyInstaller intermediate folders from earlier builds.
if exist "%BUILD_ROOT%" rmdir /s /q "%BUILD_ROOT%"
if exist "%DIST_ROOT%" rmdir /s /q "%DIST_ROOT%"
mkdir "%SERVER_DIR%" || goto :failed
mkdir "%LOCAL_DIR%" || goto :failed

"%PYTHON%" -m PyInstaller --noconfirm --clean --distpath "%SERVER_DIR%" --workpath "%BUILD_ROOT%\windows-server" "packaging\main.spec"
if errorlevel 1 goto :failed
"%PYTHON%" -m PyInstaller --noconfirm --clean --distpath "%LOCAL_DIR%" --workpath "%BUILD_ROOT%\windows-local" "packaging\main_Local.spec"
if errorlevel 1 goto :failed

mkdir "%SERVER_DIR%\data" || goto :failed
mkdir "%LOCAL_DIR%\data" || goto :failed
copy /Y "app\data\websters1828.sqlite" "%SERVER_DIR%\data\websters1828.sqlite" >nul || goto :failed
copy /Y "app\data\websters1828.sqlite" "%LOCAL_DIR%\data\websters1828.sqlite" >nul || goto :failed
copy /Y "app\data\kjv_with_strongs.sqlite" "%SERVER_DIR%\data\kjv_with_strongs.sqlite" >nul || goto :failed
copy /Y "app\data\kjv_with_strongs.sqlite" "%LOCAL_DIR%\data\kjv_with_strongs.sqlite" >nul || goto :failed
copy /Y "app\data\strongs.sqlite" "%SERVER_DIR%\data\strongs.sqlite" >nul || goto :failed
copy /Y "app\data\strongs.sqlite" "%LOCAL_DIR%\data\strongs.sqlite" >nul || goto :failed
copy /Y "app\data\kjv.sqlite" "%SERVER_DIR%\data\kjv.sqlite" >nul || goto :failed
copy /Y "app\data\kjv.sqlite" "%LOCAL_DIR%\data\kjv.sqlite" >nul || goto :failed

if exist "%BUILD_ROOT%" rmdir /s /q "%BUILD_ROOT%"
echo Windows executables created:
echo   %SERVER_DIR%\main.exe
echo   %LOCAL_DIR%\main_Local.exe
echo Bible databases were copied beside each executable under data\.
popd
exit /b 0

:failed
echo Windows executable build failed; removing partial output and intermediate build files.
if exist "%BUILD_ROOT%" rmdir /s /q "%BUILD_ROOT%"
if exist "%DIST_ROOT%" rmdir /s /q "%DIST_ROOT%"
popd
exit /b 1
