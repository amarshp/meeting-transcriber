# Quick Start Guide

Get up and running in 10 minutes!

## Prerequisites Check

Before starting, verify you have:
- [ ] Windows 10/11
- [ ] Python 3.8+ installed
- [ ] NVIDIA GPU (recommended)
- [ ] Administrator access

## 5-Step Setup

### Step 1: Install Dependencies (5 min)

```bash
pip install -r requirements.txt
```

**If PyAudio fails**, download from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio

### Step 2: Setup HuggingFace (2 min)

1. Visit https://huggingface.co/ and create free account
2. Accept model terms: https://huggingface.co/pyannote/speaker-diarization-3.1
3. Get token: https://huggingface.co/settings/tokens
4. Set environment variable:

```cmd
set HF_TOKEN=hf_your_token_here
```

### Step 3: Enable Stereo Mix (1 min)

1. Right-click speaker icon → "Sounds"
2. "Recording" tab
3. Right-click → "Show Disabled Devices"
4. Enable "Stereo Mix"

### Step 4: First Run (1 min)

```bash
cd src
python main.py
```

Wait for models to download (happens once, ~1.5GB).

### Step 5: Test It (1 min)

1. Play a YouTube video with speech
2. Press **Ctrl+Shift+F9** (start recording)
3. Let it run for 30 seconds
4. Press **Ctrl+Shift+F10** (stop recording)
5. Follow prompts to identify speakers
6. Check `transcripts/` folder for output!

## Common First-Time Issues

### "Cannot find audio loopback device"
- Make sure Stereo Mix is enabled (Step 3)
- Run Command Prompt as Administrator

### "HF_TOKEN not found"
- Verify: `echo %HF_TOKEN%`
- If empty, re-run: `set HF_TOKEN=your_token`

### "CUDA not available"
- Transcription will still work, just slower
- Or install CUDA: https://developer.nvidia.com/cuda-downloads

### Hotkeys not working
- Run as Administrator (required for global hotkeys)
- Try alternative keys in config/config.yaml

## Your First Meeting

1. **Start the app**: `python src/main.py`
2. **Join your Teams meeting**
3. **Press Ctrl+Shift+F9** when meeting starts
4. **See live transcription** in console
5. **Press Ctrl+Shift+F10** when meeting ends
6. **Identify speakers** using the samples shown
7. **Name the meeting**
8. **Done!** Find transcript in `transcripts/YYYY-MM-DD/`

## Tips

- **Test first**: Try with YouTube before real meeting
- **Check audio**: Ensure Stereo Mix is capturing system audio
- **Run as Admin**: Prevents hotkey issues
- **Adjust model**: Edit `config/config.yaml` to use `tiny.en` for faster processing

## Next Steps

- Read full [README.md](README.md) for advanced configuration
- Customize keyboard shortcuts in `config/config.yaml`
- Test individual components (see README Testing section)

## Need Help?

1. Check console output for specific error messages
2. Verify all prerequisites are met
3. Test components individually:
   - `python src/audio_capture.py` (test audio)
   - `python src/transcription.py` (test Whisper)
   - `python src/diarization.py` (test speaker detection)
   - `python src/hotkey_handler.py` (test shortcuts)

Happy transcribing! 🎤→📝
