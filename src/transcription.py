"""
Real-time transcription engine using faster-whisper.
Processes audio chunks and returns timestamped transcripts.
"""

from faster_whisper import WhisperModel
import numpy as np
import threading
import queue
from typing import List, Dict, Optional
import time


class TranscriptionSegment:
    """Represents a single transcribed segment with timing."""

    def __init__(self, start: float, end: float, text: str):
        self.start = start
        self.end = end
        self.text = text

    def __repr__(self):
        return f"[{self.start:.2f}s - {self.end:.2f}s] {self.text}"


class TranscriptionEngine:
    """
    Real-time transcription engine using faster-whisper with GPU acceleration.
    Processes audio chunks in parallel with recording.
    """

    def __init__(self,
                 model_size: str = "base.en",
                 device: str = "cuda",
                 compute_type: str = "float16",
                 beam_size: int = 1):
        """
        Initialize transcription engine.

        Args:
            model_size: Whisper model size (tiny.en, base.en, small.en, medium.en)
            device: Device to run on (cuda for GPU, cpu for CPU)
            compute_type: Computation type (float16 for GPU, int8 for CPU)
            beam_size: Beam size for decoding (1=fastest, 5=most accurate)
        """
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.beam_size = beam_size

        self.model = None
        self._initialized = False
        self.sample_rate = 16000

        # Threading components
        self.processing_thread = None
        self.stop_event = threading.Event()
        self.input_queue = queue.Queue()
        self.output_queue = queue.Queue()

        # Transcription results
        self.segments = []
        self.lock = threading.Lock()

        # Track cumulative time offset
        self.time_offset = 0.0

    def initialize(self) -> bool:
        """Load Whisper model. This may take a few seconds on first run.

        Returns:
            True if successful, False otherwise
        """
        if self._initialized:
            return True
            
        print(f"Loading Whisper model '{self.model_size}' on {self.device}...")

        try:
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type
            )
            self._initialized = True
            print("Whisper model loaded successfully")
            return True

        except Exception as e:
            print(f"Error loading Whisper model: {e}")
            print("\nTroubleshooting:")
            print("- Ensure CUDA is installed if using device='cuda'")
            print("- Try device='cpu' if GPU issues persist")
            print("- Check available models: tiny.en, base.en, small.en, medium.en")
            return False

    def start_processing(self):
        """
        Start background transcription thread.
        """
        if self.processing_thread is not None:
            print("Processing already running")
            return

        self.stop_event.clear()
        self.segments = []
        self.time_offset = 0.0

        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()
        print("Transcription processing started")

    def _processing_loop(self):
        """
        Main processing loop (runs in background thread).
        Pulls audio chunks from input queue and transcribes them.
        """
        try:
            while not self.stop_event.is_set():
                try:
                    # Get audio chunk from queue (non-blocking with timeout)
                    chunk_data = self.input_queue.get(timeout=0.5)

                    if chunk_data is None:
                        # Signal to stop processing
                        break

                    audio_chunk, chunk_start_time = chunk_data

                    # Transcribe chunk
                    segments = self._transcribe_chunk(audio_chunk, chunk_start_time)

                    # Store segments
                    with self.lock:
                        self.segments.extend(segments)

                    # Send to output queue for real-time display
                    for segment in segments:
                        self.output_queue.put(segment)

                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"Error processing chunk: {e}")
                    continue

        except Exception as e:
            print(f"Error in processing loop: {e}")

    def _transcribe_chunk(self,
                          audio_chunk: np.ndarray,
                          chunk_start_time: float) -> List[TranscriptionSegment]:
        """
        Transcribe a single audio chunk.

        Args:
            audio_chunk: Audio data as numpy array
            chunk_start_time: Start time of this chunk in seconds

        Returns:
            List of transcription segments
        """
        # Convert int16 to float32 and normalize
        audio_float = audio_chunk.astype(np.float32) / 32768.0

        # Transcribe with faster-whisper
        segments_result, info = self.model.transcribe(
            audio_float,
            language="en",
            beam_size=self.beam_size,
            vad_filter=True,  # Voice activity detection (filter silence)
            vad_parameters=dict(min_silence_duration_ms=500)
        )

        # Convert to our segment format with adjusted timestamps
        transcribed_segments = []
        for segment in segments_result:
            # Adjust timestamps relative to overall recording
            adjusted_start = chunk_start_time + segment.start
            adjusted_end = chunk_start_time + segment.end
            text = segment.text.strip()

            if text:  # Only add non-empty segments
                seg = TranscriptionSegment(adjusted_start, adjusted_end, text)
                transcribed_segments.append(seg)

        return transcribed_segments

    def add_audio_chunk(self, audio_chunk: np.ndarray, start_time: float):
        """
        Add audio chunk to transcription queue.

        Args:
            audio_chunk: Audio data as numpy array
            start_time: Start time of this chunk in overall recording
        """
        self.input_queue.put((audio_chunk, start_time))

    def get_latest_segment(self, timeout: float = 0.5) -> Optional[TranscriptionSegment]:
        """
        Get latest transcribed segment (non-blocking).

        Args:
            timeout: Maximum time to wait for segment

        Returns:
            TranscriptionSegment or None if queue empty
        """
        try:
            return self.output_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def stop_processing(self):
        """
        Stop transcription processing and wait for thread to finish.
        """
        print("Stopping transcription processing...")

        # Signal stop
        self.input_queue.put(None)
        self.stop_event.set()

        # Wait for thread to finish
        if self.processing_thread:
            self.processing_thread.join(timeout=10.0)
            self.processing_thread = None

        print("Transcription processing stopped")

    def get_all_segments(self) -> List[TranscriptionSegment]:
        """
        Get all transcribed segments.

        Returns:
            List of all transcription segments
        """
        with self.lock:
            return list(self.segments)

    def get_full_transcript(self) -> str:
        """
        Get full transcript as formatted text.

        Returns:
            Complete transcript with timestamps
        """
        with self.lock:
            if not self.segments:
                return ""

            lines = []
            for segment in self.segments:
                timestamp = self._format_timestamp(segment.start)
                lines.append(f"[{timestamp}] {segment.text}")

            return "\n".join(lines)

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """
        Format seconds as HH:MM:SS or MM:SS.

        Args:
            seconds: Time in seconds

        Returns:
            Formatted timestamp string
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"


# Test function
if __name__ == "__main__":
    print("Transcription Engine Test")
    print("This will test transcription with a synthetic audio sample.\n")

    engine = TranscriptionEngine(
        model_size="base.en",
        device="cuda",
        compute_type="float16"
    )

    if engine.initialize():
        # Generate test audio (5 seconds of silence)
        # In a real test, you'd load an actual audio file
        test_audio = np.zeros(16000 * 5, dtype=np.int16)

        print("\nTranscribing test audio...")
        segments = engine._transcribe_chunk(test_audio, 0.0)

        if segments:
            print(f"\nTranscribed {len(segments)} segments:")
            for seg in segments:
                print(seg)
        else:
            print("No speech detected (expected for silent audio)")

        print("\nTest complete! Engine is ready.")
    else:
        print("Failed to initialize engine")
