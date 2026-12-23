@echo off
setlocal
cd /d "%~dp0"

set "PYTHON="
py -3.12 --version >nul 2>&1 && set "PYTHON=py -3.12"
if not defined PYTHON (
    py -3 --version >nul 2>&1 && set "PYTHON=py -3"
)
if not defined PYTHON (
    python --version >nul 2>&1 && set "PYTHON=python"
)

if not defined PYTHON (
    echo Python was not found.
    echo Install Python 3.12 and enable "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)

%PYTHON% -c "import pygame" >nul 2>&1
if errorlevel 1 (
    echo Installing game dependencies...
    %PYTHON% -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 (
        echo.
        echo Dependency installation failed.
        pause
        exit /b 1
    )
)

%PYTHON% "%~dp0main.py"
if errorlevel 1 pause
exit /b 0
