@echo off
setlocal
set "APP_EXE=%~dp0..\BibleStudyApp.exe"
if not exist "%APP_EXE%" (
    echo BibleStudyApp.exe was not found beside this scripts folder.
    pause
    exit /b 1
)
start "" "%APP_EXE%"
