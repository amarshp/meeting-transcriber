@echo off
REM Meeting Transcriber Launcher
REM Run this script as Administrator for best results

echo ================================================
echo Meeting Transcriber v1.0
echo ================================================
echo.

REM Check if HF_TOKEN is set
if "%HF_TOKEN%"=="" (
    echo WARNING: HF_TOKEN environment variable not set
    echo.
    echo Please set your HuggingFace token:
    echo   set HF_TOKEN=your_token_here
    echo.
    echo Or press Ctrl+C to exit and set it first.
    echo.
    pause
)

REM Run from project root
echo Starting Meeting Transcriber...
echo.
python src\main.py

REM If error occurred, pause to see message
if errorlevel 1 (
    echo.
    echo ERROR: Application encountered an error
    pause
)
