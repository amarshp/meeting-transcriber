@echo off
REM Meeting Transcriber Launcher with UV Environment
echo ================================================
echo Meeting Transcriber v1.0 (UV Environment)
echo ================================================
echo.

REM Check if virtual environment exists
if not exist ".venv\Scripts\activate.bat" (
    echo ERROR: Virtual environment not found
    echo Please run: uv_setup.bat first
    pause
    exit /b 1
)

REM Activate virtual environment
call .venv\Scripts\activate

REM Check if HF_TOKEN is set
if "%HF_TOKEN%"=="" (
    echo WARNING: HF_TOKEN environment variable not set
    echo.
    echo For speaker diarization, set your HuggingFace token:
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
