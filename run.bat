@echo off
REM ============================================================
REM  LonBridge - one-click start for Windows.
REM  Double-click this file. Close the window to stop the app.
REM ============================================================
title LonBridge
cd /d "%~dp0"

REM 1. Check that Python is installed
where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found.
    echo Install Python 3.10 or newer from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during installation.
    pause
    exit /b 1
)

REM 2. Create the virtual environment the first time
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Could not create the virtual environment.
        pause
        exit /b 1
    )
)

REM 3. Install Flask and pytest (quick if already installed)
echo Installing requirements...
"venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo Could not install the requirements. Check your internet connection.
    pause
    exit /b 1
)

REM 4. Open the browser after 3 seconds, while the server starts
start "" /b cmd /c "ping -n 4 127.0.0.1 >nul & start http://127.0.0.1:5000"

REM 5. Start the app (debug mode only here, on your own laptop)
set LONBRIDGE_DEBUG=1
echo.
echo  LonBridge is running at http://127.0.0.1:5000
echo  Close this window (or press Ctrl+C) to stop it.
echo.
"venv\Scripts\python.exe" app.py
pause
