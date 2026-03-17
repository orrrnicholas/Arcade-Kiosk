@echo off
REM Quick launcher for Video Poker Arcade Kiosk
REM Windows batch file

echo ========================================
echo Video Poker Arcade Kiosk
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    echo.
    pause
    exit /b 1
)

REM Check if dependencies are installed
echo Checking dependencies...
python -c "import pygame" >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
)

echo.
echo Starting game...
echo.
python main.py

if errorlevel 1 (
    echo.
    echo ERROR: Game exited with an error
    pause
)
