"""
Main orchestrator for the Meeting Transcriber tool.
Coordinates all components and manages the recording workflow.
"""

import os
import sys
import warnings
import yaml
import time
import tempfile
from datetime import datetime
from enum import Enum

# Suppress noisy warnings that don't affect functionality
warnings.filterwarnings('ignore', message='.*torchcodec.*')
warnings.filterwarnings('ignore', message='.*libtorchcodec.*')

from audio_capture import AudioCapture
from transcription import TranscriptionEngine
# Lazy import for diarization to speed up startup
# from diarization import DiarizationEngine
from hotkey_handler import HotkeyHandler
from post_processor import PostProcessor
from file_manager import FileManager


class State(Enum):
    """Application state machine states."""
    IDLE = "idle"
    RECORDING = "recording"
    PROCESSING = "processing"
    COMPLETE = "complete"


class MeetingTranscriber:
    """
    Main application class that orchestrates the meeting transcription workflow.
    """

    def __init__(self, config_path: str = "config/config.yaml"):
        """
        Initialize transcriber with configuration.

        Args:
            config_path: Path to configuration file
        """
        # Resolve config path relative to project root (parent of src/)
        if not os.path.isabs(config_path):
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(project_root, config_path)
        self.config = self._load_config(config_path)
        self.state = State.IDLE

        # Components
        self.audio_capture = None
        self.transcription_engine = None
        self.diarization_engine = None
        self.hotkey_handler = None
        self.post_processor = None
        self.file_manager = None

        # Recording session data
        self.recording_start_time = None
        self.temp_audio_file = None

    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            print("Using default configuration")
            return self._default_config()

    @staticmethod
    def _default_config() -> dict:
        """Return default configuration."""
        return {
            'hotkeys': {
                'start': 'ctrl+shift+f9',
                'stop': 'ctrl+shift+f10'
            },
            'whisper': {
                'model': 'base.en',
                'device': 'cuda',
                'compute_type': 'float16',
                'beam_size': 1
            },
            'diarization': {
                'enabled': True,
                'hf_token': '',
                'min_speakers': 1,
                'max_speakers': 10
            },
            'audio': {
                'sample_rate': 16000,
                'chunk_duration': 5,
                'overlap': 1
            },
            'output': {
                'format': 'markdown',
                'include_timestamps': True,
                'base_directory': 'transcripts'
            }
        }

    def initialize(self) -> bool:
        """
        Initialize all components.

        Returns:
            True if successful, False otherwise
        """
        print("\n" + "=" * 60)
        print("MEETING TRANSCRIBER - INITIALIZATION")
        print("=" * 60)

        # Initialize audio capture
        print("\n[1/5] Initializing audio capture...")
        audio_config = self.config.get('audio', {})
        self.audio_capture = AudioCapture(
            sample_rate=audio_config.get('sample_rate', 16000),
            chunk_duration=audio_config.get('chunk_duration', 5),
            overlap=audio_config.get('overlap', 1),
            preferred_device=audio_config.get('device_index')
        )

        if not self.audio_capture.initialize():
            print("❌ Failed to initialize audio capture")
            return False
        print("✓ Audio capture ready")

        # Defer transcription engine initialization to save startup time
        print("\n[2/5] Transcription engine configured...")
        whisper_config = self.config.get('whisper', {})
        self.transcription_engine = TranscriptionEngine(
            model_size=whisper_config.get('model', 'base.en'),
            device=whisper_config.get('device', 'cuda'),
            compute_type=whisper_config.get('compute_type', 'float16'),
            beam_size=whisper_config.get('beam_size', 1)
        )
        # Model will be loaded on first recording
        print("✓ Whisper model will load on first recording")

        # Defer diarization initialization to save startup time
        diarization_config = self.config.get('diarization', {})
        if diarization_config.get('enabled', True):
            print("\n[3/5] Diarization configured (will load when needed)...")
            hf_token = diarization_config.get('hf_token') or os.environ.get('HF_TOKEN')
            # Store config but don't initialize yet
            self._diarization_config = {'enabled': True, 'hf_token': hf_token}
            self.diarization_engine = None
            print("✓ Speaker diarization will load after recording")
        else:
            print("\n[3/5] Diarization disabled in config")
            self._diarization_config = {'enabled': False}
            self.diarization_engine = None

        # Initialize hotkey handler (optional - not needed for Enter-to-stop mode)
        print("\n[4/5] Initializing hotkey handler...")
        try:
            hotkey_config = self.config.get('hotkeys', {})
            self.hotkey_handler = HotkeyHandler(
                start_hotkey=hotkey_config.get('start', 'ctrl+shift+f9'),
                stop_hotkey=hotkey_config.get('stop', 'ctrl+shift+f10')
            )
            self.hotkey_handler.register_start_callback(self.start_recording)
            self.hotkey_handler.register_stop_callback(self.stop_recording)
            print("✓ Hotkey handler ready (not needed for this mode)")
        except Exception as e:
            print(f"⚠ Hotkey handler skipped: {e}")
            print("  Using Enter-to-stop mode instead")
            self.hotkey_handler = None

        # Initialize file manager and post processor
        print("\n[5/5] Initializing file manager...")
        output_config = self.config.get('output', {})
        self.file_manager = FileManager(
            base_directory=output_config.get('base_directory', 'transcripts')
        )
        self.post_processor = PostProcessor()
        print("✓ File manager ready")

        print("\n" + "=" * 60)
        print("INITIALIZATION COMPLETE")
        print("=" * 60)

        return True

    def start_recording(self):
        """Start recording (called by hotkey)."""
        if self.state != State.IDLE:
            print(f"\n⚠ Cannot start recording - currently {self.state.value}")
            return

        print("\n" + "=" * 60)
        print("STARTING RECORDING")
        print("=" * 60)

        self.state = State.RECORDING
        self.recording_start_time = time.time()

        # Lazy load transcription engine on first use
        if not hasattr(self.transcription_engine, '_initialized') or not self.transcription_engine._initialized:
            print("Loading Whisper model (first time only)...")
            if not self.transcription_engine.initialize():
                print("❌ Failed to initialize transcription engine")
                self.state = State.IDLE
                return
            print("✓ Whisper model loaded")

        # Start audio capture
        if not self.audio_capture.start_recording():
            print("❌ Failed to start audio capture")
            self.state = State.IDLE
            return

        # Start transcription processing
        self.transcription_engine.start_processing()

        print("\n✓ Recording in progress...")
        print("Press ENTER to stop recording\n")

        # Display live transcription
        self._display_live_transcription()

    def _display_live_transcription(self):
        """Display live transcription as it becomes available."""
        import threading

        def display_loop():
            print("=" * 60)
            print("LIVE TRANSCRIPT")
            print("=" * 60 + "\n")

            while self.state == State.RECORDING:
                # Get audio chunk
                audio_chunk = self.audio_capture.get_audio_chunk(timeout=0.5)

                if audio_chunk is not None:
                    # Calculate time offset for this chunk
                    elapsed_time = time.time() - self.recording_start_time
                    self.transcription_engine.add_audio_chunk(audio_chunk, elapsed_time)

                # Display any new transcription segments
                segment = self.transcription_engine.get_latest_segment(timeout=0.1)
                if segment is not None:
                    timestamp = self._format_timestamp(segment.start)
                    print(f"[{timestamp}] {segment.text}")

        threading.Thread(target=display_loop, daemon=True).start()

    def stop_recording(self):
        """Stop recording and begin post-processing (called by hotkey)."""
        if self.state != State.RECORDING:
            print(f"\n⚠ No recording in progress")
            return

        print("\n" + "=" * 60)
        print("STOPPING RECORDING")
        print("=" * 60)

        self.state = State.PROCESSING

        # Calculate duration
        recording_duration = time.time() - self.recording_start_time

        print(f"\nRecording duration: {self._format_duration(recording_duration)}")
        print("\nProcessing recording...")

        # Stop audio capture
        self.audio_capture.stop_recording()

        # Save audio to temporary file
        self.temp_audio_file = tempfile.mktemp(suffix=".wav")
        self.audio_capture.save_audio(self.temp_audio_file)

        # Stop transcription processing
        self.transcription_engine.stop_processing()

        # Get all transcription segments
        transcript_segments = self.transcription_engine.get_all_segments()
        print(f"\n✓ Transcribed {len(transcript_segments)} segments")

        # Perform diarization (lazy load if enabled)
        speaker_segments = []
        if self._diarization_config.get('enabled', False):
            # Lazy import and initialize diarization
            if self.diarization_engine is None:
                print("\nLoading speaker diarization model...")
                try:
                    from diarization import DiarizationEngine
                    hf_token = self._diarization_config.get('hf_token')
                    self.diarization_engine = DiarizationEngine(hf_token=hf_token)
                    if not self.diarization_engine.initialize():
                        print("⚠ Diarization unavailable (will use 'Speaker' labels)")
                        self.diarization_engine = None
                except Exception as e:
                    print(f"⚠ Failed to load diarization: {e}")
                    self.diarization_engine = None
            
            if self.diarization_engine:
                print("Performing speaker diarization (this may take a minute)...")
                diarization_config = self.config.get('diarization', {})
                speaker_segments = self.diarization_engine.diarize_audio(
                    self.temp_audio_file,
                    min_speakers=diarization_config.get('min_speakers', 1),
                    max_speakers=diarization_config.get('max_speakers', 10)
                )

        # Merge transcript with diarization
        if self.diarization_engine:
            diarized_transcript = self.diarization_engine.merge_with_transcript(
                transcript_segments, speaker_segments
            )
        else:
            # No diarization - create simple DiarizedTranscript objects with default speaker
            from diarization import DiarizedTranscript
            print("\n⚠ Diarization disabled - using default speaker label")
            diarized_transcript = [
                DiarizedTranscript(seg.start, seg.end, seg.text, "Speaker")
                for seg in transcript_segments
            ]

        # Get speaker statistics
        speaker_stats = {}
        if self.diarization_engine and speaker_segments:
            speaker_stats = self.diarization_engine.get_speaker_statistics(speaker_segments)

        # Interactive speaker identification (skip if no diarization)
        if self.diarization_engine and speaker_segments:
            speaker_map = self.post_processor.identify_speakers(
                diarized_transcript,
                speaker_stats
            )

            if not speaker_map:
                print("\n⚠ Speaker identification cancelled")
                self._cleanup_session()
                return

            # Apply speaker mapping
            diarized_transcript = self.post_processor.apply_speaker_mapping(
                diarized_transcript,
                speaker_map
            )
        else:
            print("\n⚠ Skipping speaker identification (diarization not available)")

        # Collect meeting name
        meeting_name = self.post_processor.collect_meeting_name()

        # Save transcript and also copy the recorded WAV alongside it
        output_config = self.config.get('output', {})
        filepath = self.file_manager.save_transcript(
            meeting_name=meeting_name,
            diarized_transcript=diarized_transcript,
            total_duration=recording_duration,
            format=output_config.get('format', 'markdown'),
            include_timestamps=output_config.get('include_timestamps', True),
            audio_src=self.temp_audio_file
        )

        print("\n" + "=" * 60)
        print("TRANSCRIPTION COMPLETE")
        print("=" * 60)
        print(f"\n✓ Transcript saved: {filepath}")
        print(f"✓ Duration: {self._format_duration(recording_duration)}")
        print(f"✓ Segments: {len(diarized_transcript)}")
        print(f"✓ Speakers: {len(set(seg.speaker for seg in diarized_transcript))}")

        # Cleanup
        self._cleanup_session()

    def _cleanup_session(self):
        """Clean up after recording session."""
        # The temp audio file is moved (not copied) by file_manager,
        # so only delete if it still exists (e.g. on error/cancel)
        if self.temp_audio_file and os.path.exists(self.temp_audio_file):
            os.remove(self.temp_audio_file)
        self.temp_audio_file = None

        self.recording_start_time = None
        self.state = State.IDLE

        print("\nSession complete!\n")

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """Format seconds as MM:SS."""
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes:02d}:{secs:02d}"

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """Format duration as human-readable string."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        parts = []
        if hours > 0:
            parts.append(f"{hours}h")
        if minutes > 0:
            parts.append(f"{minutes}m")
        if secs > 0 or not parts:
            parts.append(f"{secs}s")

        return " ".join(parts)

    def run(self):
        """Main run loop."""
        if not self.initialize():
            print("\n❌ Initialization failed. Exiting.")
            return

        print("\n" + "=" * 60)
        print("READY TO TRANSCRIBE")
        print("=" * 60)
        print("\nStarting recording automatically...")
        print("Press ENTER to stop recording")
        print("\n" + "=" * 60 + "\n")

        try:
            # Start recording immediately
            self.start_recording()

            # Wait for user to press Enter to stop
            input()  # Blocks until Enter is pressed

            # Stop recording
            print("\nStopping recording...")
            self.stop_recording()

        except KeyboardInterrupt:
            print("\n\nInterrupted! Stopping recording...")
            if self.state == State.RECORDING:
                self.stop_recording()
        finally:
            self.cleanup()

    def cleanup(self):
        """Clean up resources."""
        if self.hotkey_handler:
            self.hotkey_handler.stop_listening()

        if self.audio_capture:
            self.audio_capture.cleanup()

        if self.temp_audio_file and os.path.exists(self.temp_audio_file):
            os.remove(self.temp_audio_file)

        print("Goodbye!")


def main():
    """Entry point."""
    print("\n" + "=" * 60)
    print("MEETING TRANSCRIBER v1.0")
    print("Local Speech-to-Text with Speaker Diarization")
    print("=" * 60)

    # Check Python version
    if sys.version_info < (3, 8):
        print("\n❌ Python 3.8 or higher required")
        sys.exit(1)

    # Create and run transcriber
    transcriber = MeetingTranscriber()
    transcriber.run()


if __name__ == "__main__":
    main()
