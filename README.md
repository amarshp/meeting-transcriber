# Meeting Transcriber 🎙️

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Windows](https://img.shields.io/badge/platform-Windows-blue.svg)](https://www.microsoft.com/windows)

A local, privacy-focused meeting transcription tool with real-time speech-to-text and speaker diarization. Perfect for transcribing Microsoft Teams, Zoom, or any other meeting audio on Windows.

## ✨ Features

- 🎯 **System Audio Capture**: Records directly from Windows system output (no meeting bots required)
- ⚡ **Real-Time Transcription**: Near real-time speech-to-text using faster-whisper
- 👥 **Speaker Diarization**: Automatic speaker separation using pyannote.audio
- ⌨️ **Global Hotkeys**: Start/stop recording with keyboard shortcuts
- 🎨 **Interactive CLI**: Review speaker samples and map to real names
- 📝 **Formatted Output**: Save transcripts as Markdown with timestamps
- 🔒 **100% Local**: Everything runs on your machine - complete privacy
- 💻 **CPU & GPU Support**: Works on CPU-only systems or leverages NVIDIA GPUs

## 📋 Prerequisites

- **Windows 10/11**
- **Python 3.8+** (Python 3.11-3.12 recommended)
- **HuggingFace account** (free, for speaker diarization)
- **Optional**: NVIDIA GPU with CUDA for faster processing

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/meeting-transcriber.git
cd meeting-transcriber
```

### 2. Set Up Environment

**Option A: Using UV (Recommended - 10x faster)**

```bash
# Install UV
pip install uv

# Run automated setup
uv_setup.bat
```

**Option B: Using pip**

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

> **Note on PyTorch**: The installation automatically uses CPU-only PyTorch. For GPU acceleration, see the [GPU Setup](#gpu-setup-optional) section.

### 3. Configure the Application

Copy the example config and customize:

```bash
copy config\config.yaml.example config\config.yaml
```

Edit `config/config.yaml` with your preferences (see [Configuration](#configuration) section).

### 4. Set Up HuggingFace Token

Speaker diarization requires a free HuggingFace account and token:

1. Create account at https://huggingface.co/
2. Accept model terms at https://huggingface.co/pyannote/speaker-diarization-3.1
3. Get access token from https://huggingface.co/settings/tokens
4. Set environment variable:

**Windows Command Prompt:**
```cmd
set HF_TOKEN=your_token_here
```

**Windows PowerShell:**
```powershell
$env:HF_TOKEN="your_token_here"
```

**Or add to config file** (`config/config.yaml`):
```yaml
diarization:
  hf_token: "your_token_here"
```

### 5. Enable Audio Capture

To capture system audio, enable Stereo Mix:

1. Right-click speaker icon in system tray
2. Select "Sounds"
3. Go to "Recording" tab
4. Right-click empty area → "Show Disabled Devices"
5. Right-click "Stereo Mix" → "Enable"
6. Set as default device (optional)

If Stereo Mix is not available, check your audio driver settings or use Realtek HD Audio Manager.

## 📖 Usage

### Running the Application

**Using the batch file:**
```bash
uv_run.bat
```

**Or manually:**
```bash
.venv\Scripts\activate
python src\main.py
```

### Basic Workflow

1. **Start the application** (see above)

2. **Configure audio device**: On first run, the app will show available audio devices. Note the device index for your microphone or system audio.

3. **Update config** (optional): Set `device_index` in `config/config.yaml` to your preferred device.

4. **Start recording**: The app starts recording automatically, or press **Ctrl+Shift+F9**
   - Live transcription appears in console

5. **Stop recording**: Press **ENTER** or **Ctrl+Shift+F10**
   - Processing begins automatically

6. **Identify speakers** (if diarization enabled):
   - Review sample transcript for each detected speaker
   - Enter real name for each speaker

7. **Enter meeting name**: Provide a descriptive name

8. **Done!** Transcript saved to `transcripts/YYYY-MM-DD/meeting_name/`
   - `meeting_name.md` - Formatted transcript
   - `meeting_name.wav` - Audio recording

## ⚙️ Configuration

Edit `config/config.yaml` to customize:

```yaml
# Keyboard Shortcuts
hotkeys:
  start: "ctrl+shift+f9"
  stop: "ctrl+shift+f10"

# Whisper Settings (balance speed vs accuracy)
whisper:
  model: "base.en"  # tiny.en (fastest) → medium.en (most accurate)
  device: "cuda"    # cuda (GPU) or cpu
  compute_type: "float16"  # float16 (GPU) or int8 (CPU)

# Diarization Settings
diarization:
  enabled: true
  min_speakers: 1
  max_speakers: 10

# Audio Settings
audio:
  sample_rate: 16000
  chunk_duration: 5  # seconds per chunk
  overlap: 1  # overlap for context

# Output Settings
output:
  format: "markdown"  # markdown or txt
  include_timestamps: true
  base_directory: "transcripts"
```

### Model Selection

Choose Whisper model based on your needs:

| Model | Speed | Accuracy | VRAM | Best For |
|-------|-------|----------|------|----------|
| tiny.en | Fastest | Good | ~1GB | Quick notes, low GPU memory |
| base.en | Fast | Better | ~2GB | **Recommended for most users** |
| small.en | Medium | Great | ~3GB | Higher accuracy needed |
| medium.en | Slow | Best | ~5GB | Maximum accuracy |

## 📊 Output Format

Transcripts are saved in meeting-specific folders:

```
transcripts/
  2026-02-16/
    Team_Standup/
      Team_Standup.md
      Team_Standup.wav
    Project_Review/
      Project_Review.md
      Project_Review.wav
```

### Markdown Format Example:

```markdown
# Team Standup Meeting

**Date:** 2026-02-16
**Duration:** 15 minutes 30 seconds
**Participants:** John Smith, Sarah Johnson, Mike Davis

---

## Transcript

**[00:00:15] John Smith:** Good morning everyone, let's start the standup.

**[00:00:32] Sarah Johnson:** Thanks John. Yesterday I completed the API integration...

**[00:05:12] Mike Davis:** I'm working on the frontend redesign...
```

## 🔧 Troubleshooting

### Audio Capture Issues

**Problem**: "Cannot find audio loopback device"

**Solutions**:
- Enable Stereo Mix (see Installation step 5)
- Update audio drivers (Realtek, etc.)
- Try different audio device in Windows settings
- Run as Administrator

### CUDA/GPU Issues

**Problem**: "CUDA not available" or slow transcription

**Solutions**:
- Verify CUDA installation: `nvcc --version`
- Install compatible PyTorch: visit https://pytorch.org/get-started/locally/
- Check GPU with: `python -c "import torch; print(torch.cuda.is_available())"`
- Fallback: Change config to `device: "cpu"` (slower but works)

### HuggingFace Token Issues

**Problem**: "HF_TOKEN not found" or diarization fails

**Solutions**:
- Verify token is set: `echo %HF_TOKEN%` (cmd) or `echo $env:HF_TOKEN` (PowerShell)
- Accept model terms at https://huggingface.co/pyannote/speaker-diarization-3.1
- Regenerate token if expired
- Add directly to config.yaml

### Hotkey Not Working

**Problem**: Keyboard shortcuts don't trigger recording

**Solutions**:
- Run as Administrator (required for global hotkeys)
- Check for conflicting applications using same shortcuts
- Change shortcuts in config.yaml
- Verify keyboard library installed: `pip show keyboard`

### Performance Issues

**Problem**: Transcription lags behind real-time

**Solutions**:
- Use smaller Whisper model (base.en → tiny.en)
- Reduce beam_size to 1 in config
- Increase chunk_duration to 10 seconds
- Close other GPU-intensive applications
- Upgrade GPU if consistently slow

## 🚀 GPU Setup (Optional)

For faster transcription with NVIDIA GPUs:

### 1. Install CUDA Toolkit

Download CUDA 11.8 or 12.x from: https://developer.nvidia.com/cuda-downloads

### 2. Install GPU PyTorch

```bash
# Uninstall CPU version
uv pip uninstall torch torchaudio

# Install GPU version
uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 3. Update Config

Edit `config/config.yaml`:
```yaml
whisper:
  device: "cuda"
  compute_type: "float16"
```

### 4. Verify

```bash
python -c "import torch; print('CUDA available:', torch.cuda.is_available())"
```

## 🏗️ Project Structure

```
meeting-transcriber/
├── config/
│   ├── config.yaml.example    # Configuration template
│   └── config.yaml            # Your config (gitignored)
├── src/
│   ├── main.py                # Main application
│   ├── audio_capture.py       # Audio recording
│   ├── transcription.py       # Whisper integration
│   ├── diarization.py         # Speaker identification
│   ├── hotkey_handler.py      # Keyboard shortcuts
│   ├── post_processor.py      # Speaker mapping
│   └── file_manager.py        # Output formatting
├── transcripts/               # Generated transcripts
├── requirements.txt           # Python dependencies
├── uv_setup.bat              # UV setup script
├── uv_run.bat                # UV run script
└── README.md                 # This file
```

## 🧪 Testing Components

Test individual components:

```bash
# Test audio capture
python src/audio_capture.py

# Test transcription
python src/transcription.py

# Test diarization
python src/diarization.py
```

## 💡 Tips & Best Practices

- **Audio Quality**: Use headphones during meetings for clearer system audio capture
- **Model Selection**: Start with `base.en` - it's the best balance of speed and accuracy
- **Speaker Diarization**: Works best with 2-5 speakers; struggles with 10+
- **Long Meetings**: For 2+ hour meetings, consider stopping and restarting halfway
- **Privacy**: All processing is local - no data leaves your machine

## 🤝 Contributing

Contributions are welcome! Feel free to:

- Report bugs
- Suggest features
- Submit pull requests
- Improve documentation

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

This project uses:
- [faster-whisper](https://github.com/guillaumekln/faster-whisper) (MIT License)
- [pyannote.audio](https://github.com/pyannote/pyannote-audio) (MIT License)
- [Whisper](https://github.com/openai/whisper) by OpenAI (MIT License)

## 🙏 Acknowledgments

- **OpenAI** for Whisper speech recognition
- **CNRS** for pyannote.audio diarization toolkit
- **Systran** for faster-whisper optimization

## ⚠️ Known Limitations

- Windows-only (uses WASAPI)
- Struggles with overlapping speech
- May confuse similar voices
- Teams/Zoom audio compression can reduce accuracy

---

**Built with ❤️ for better meeting productivity**
