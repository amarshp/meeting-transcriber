# Quick Start with UV

## 🚀 One-Command Setup

```cmd
cd "C:\Users\apedapati\Documents\Meeting Transcriber"
uv_setup.bat
```

That's it! UV will:
- Install itself if needed
- Create virtual environment (.venv)
- Install all dependencies (blazing fast!)
- Verify the installation

## ⚡ Why UV?

UV is **10-100x faster** than pip:
- Installing all dependencies: ~30 seconds (vs 5+ minutes with pip)
- Better dependency resolution (no more conflicts)
- More reliable installation
- Modern Python tooling

## 📝 Daily Usage

### Option 1: Auto-run Script (Easiest)
```cmd
./uv_run.bat
```

### Option 2: Manual
```cmd
.venv\Scripts\activate
set HF_TOKEN=your_token
python src\main.py
```

## 🔧 Common Tasks

### Install missing package
```cmd
.venv\Scripts\activate
uv pip install package-name
```

### Update all dependencies
```cmd
.venv\Scripts\activate
uv pip install -r requirements.txt --upgrade
```

### Fix PyAudio (Windows)
```cmd
# Download wheel: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
.venv\Scripts\activate
uv pip install PyAudio-0.2.14-cp312-cp312-win_amd64.whl
```

### Check what's installed
```cmd
.venv\Scripts\activate
uv pip list
```

## ✅ Verify Setup

```cmd
.venv\Scripts\activate
python check_system.py
```

## 🆘 Troubleshooting

### "UV not found"
```cmd
pip install uv
```

### "Virtual environment not found"
```cmd
uv_setup.bat
```

### Start fresh
```cmd
rmdir /s /q .venv
uv_setup.bat
```

## 📚 UV vs Pip Comparison

| Task | Traditional Pip | UV |
|------|----------------|-----|
| Install all deps | 5-10 minutes | 30-60 seconds |
| Create venv | `python -m venv` | `uv venv` |
| Install package | `pip install` | `uv pip install` |
| Resolve conflicts | Often fails | Smart resolution |
| Cache management | Manual | Automatic |

## 🎯 Next Steps

After setup completes:
1. Set HuggingFace token: `set HF_TOKEN=your_token`
2. Enable Stereo Mix (see README.md)
3. Run: `uv_run.bat`
4. Test with YouTube video
5. Use in real Teams meeting!

For complete documentation, see:
- **README.md** - Full guide
- **QUICKSTART.md** - 10-minute setup
- **UV_SETUP.md** - UV details
