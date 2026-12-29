@echo off
setlocal EnableExtensions EnableDelayedExpansion

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
pushd "%ROOT%" || exit /b 1

set "PYTHON="
if defined VIRTUAL_ENV set "PYTHON=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined PYTHON set "PYTHON=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Project virtual environment not found: %PYTHON%
    echo Activate your venv or create .venv in the project root, then install config\requirements-dev.txt.
    popd
    exit /b 1
)

"%PYTHON%" -m pytest --version >nul 2>nul
if errorlevel 1 (
    echo Pytest is not installed in the project virtual environment.
    echo Install the test dependencies with:
    echo   .venv\Scripts\python.exe -m pip install -r config\requirements-dev.txt
    popd
    exit /b 1
)

"%PYTHON%" -m pytest tests -q
set "PYTEST_EXIT=!ERRORLEVEL!"

where node >nul 2>nul
if errorlevel 1 (
    echo Node.js not found; skipped JavaScript tests in tests\*.test.js.
    set "NODE_EXIT=0"
) else (
    set "NODE_EXIT=0"
    for %%T in (tests\*.test.js) do (
        if exist "%%T" (
            node --test "%%T"
            if errorlevel 1 set "NODE_EXIT=1"
        )
    )
)

popd
if not "!PYTEST_EXIT!"=="0" exit /b !PYTEST_EXIT!
if not "!NODE_EXIT!"=="0" exit /b !NODE_EXIT!
echo All available tests passed.
exit /b 0
