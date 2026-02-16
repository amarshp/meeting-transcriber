@echo off
REM UV Environment Setup for Meeting Transcriber
echo ================================================
echo Meeting Transcriber - UV Setup
echo ================================================
echo.

REM Check if UV is installed
where uv >nul 2>nul
if errorlevel 1 (
    echo UV is not installed. Installing UV...
    pip install uv
    if errorlevel 1 (
        echo ERROR: Failed to install UV
        echo Please install manually: pip install uv
        pause
        exit /b 1
    )
)

echo UV found:
uv --version
echo.

REM Check if we're in the correct directory
if not exist "requirements.txt" (
    echo ERROR: requirements.txt not found
    echo Please run this from the Meeting Transcriber directory
    pause
    exit /b 1
)

echo [1/3] Creating virtual environment with UV...
uv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)
echo OK - Virtual environment created at .venv
echo.

echo [2/3] Installing dependencies with UV (this is fast!)...
call .venv\Scripts\activate

REM Try pyproject.toml first, fall back to requirements.txt
if exist "pyproject.toml" (
    echo Using pyproject.toml...
    uv pip install -e .
) else (
    echo Using requirements.txt...
    uv pip install -r requirements.txt
)

if errorlevel 1 (
    echo.
    echo WARNING: Some packages may have failed
    echo Common issue: PyAudio needs manual installation on Windows
    echo.
    echo Next steps for PyAudio:
    echo   1. Download from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
    echo   2. Activate venv: .venv\Scripts\activate
    echo   3. Install: uv pip install PyAudio-0.2.14-cp312-cp312-win_amd64.whl
    echo.
    pause
)
echo.

echo [3/3] Verifying installation...
python check_system.py
echo.

echo ================================================
echo UV Setup Complete!
echo ================================================
echo.
echo To use Meeting Transcriber:
echo   1. Activate environment: .venv\Scripts\activate
echo   2. Set HF token: set HF_TOKEN=your_token
echo   3. Run: python src\main.py
echo.
echo Or simply run: uv_run.bat
echo.
pause
