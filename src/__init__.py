"""
Meeting Transcriber Package
Local meeting transcription with speaker diarization
"""

__version__ = "1.0.0"
__author__ = "Meeting Transcriber Team"

from .audio_capture import AudioCapture
from .transcription import TranscriptionEngine
from .diarization import DiarizationEngine
from .hotkey_handler import HotkeyHandler
from .post_processor import PostProcessor
from .file_manager import FileManager

__all__ = [
    "AudioCapture",
    "TranscriptionEngine",
    "DiarizationEngine",
    "HotkeyHandler",
    "PostProcessor",
    "FileManager"
]
