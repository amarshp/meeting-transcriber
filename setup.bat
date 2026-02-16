@echo off
REM Setup Helper for Meeting Transcriber
echo ================================================
echo Meeting Transcriber - Setup Helper
echo ================================================
echo.

echo [1/4] Checking Python installation...
python --version
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+
    pause
    exit /b 1
)
echo OK - Python is installed
echo.

echo [2/4] Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    echo.
    echo If PyAudio failed, download from:
    echo https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
    echo.
    pause
    exit /b 1
)
echo OK - Dependencies installed
echo.

echo [3/4] Checking CUDA availability...
python -c "import torch; print('CUDA Available:', torch.cuda.is_available()); print('Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
echo.

echo [4/4] Checking HuggingFace token...
if "%HF_TOKEN%"=="" (
    echo WARNING: HF_TOKEN not set
    echo.
    echo Please set your HuggingFace token:
    echo   1. Visit https://huggingface.co/settings/tokens
    echo   2. Copy your token
    echo   3. Run: set HF_TOKEN=your_token
    echo.
) else (
    echo OK - HF_TOKEN is set
)
echo.

echo ================================================
echo Setup Complete!
echo ================================================
echo.
echo Next steps:
echo   1. Enable Stereo Mix in Windows Sound Settings
echo   2. Set HF_TOKEN if not already set
echo   3. Run: run.bat (as Administrator)
echo.
pause
