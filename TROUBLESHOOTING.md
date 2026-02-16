# Installation Troubleshooting

## Issue: MySQL-python Error

If you see "Failed to build MySQL-python", this is NOT required for Meeting Transcriber.

### Quick Fix Steps

**1. Verify you're in the correct directory:**
```cmd
cd "C:\Users\apedapati\Documents\Meeting Transcriber"
dir requirements.txt
```

**2. Clear pip cache:**
```cmd
pip cache purge
```

**3. Upgrade pip first:**
```cmd
python -m pip install --upgrade pip
```

**4. Install dependencies one by one to identify the problem:**

```cmd
REM Core dependencies (install in order)
pip install numpy
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install faster-whisper
pip install pyannote.audio
pip install keyboard
pip install prompt-toolkit
pip install PyYAML
```

**Note on PyAudio:** If PyAudio fails, download the wheel from:
https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio

Then install:
```cmd
pip install PyAudio-0.2.14-cp312-cp312-win_amd64.whl
```

### Why MySQL-python Appeared

MySQL-python should NOT be required. Possible causes:
1. Wrong directory (check with `dir requirements.txt`)
2. Old cached packages (fixed with `pip cache purge`)
3. Virtual environment issue (create fresh venv)

### Fresh Start Option

If issues persist, create a clean virtual environment:

```cmd
cd "C:\Users\apedapati\Documents\Meeting Transcriber"

REM Create virtual environment
python -m venv venv

REM Activate it
venv\Scripts\activate

REM Upgrade pip
python -m pip install --upgrade pip

REM Install dependencies
pip install -r requirements.txt
```

### Still Having Issues?

Run the system check to identify what's installed:
```cmd
python check_system.py
```

This will show which dependencies are working and which need attention.
