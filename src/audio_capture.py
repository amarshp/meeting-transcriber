"""
Audio capture module for Windows system audio (WASAPI loopback).
Captures system output audio (e.g., from Teams meetings) in real-time.
"""

import pyaudio
import wave
import threading
import queue
import numpy as np
from typing import Optional
import sys


def find_loopback_device(audio: pyaudio.PyAudio, preferred_device: Optional[int] = None) -> Optional[int]:
    """
    Find Windows WASAPI loopback device for system audio capture.

    Args:
        preferred_device: Optional device index to use (from config)

    Returns:
        Device index if found, None otherwise
    """
    # If user specified a device index, try to use it
    if preferred_device is not None:
        try:
            device_info = audio.get_device_info_by_index(preferred_device)
            if device_info['maxInputChannels'] > 0:
                print(f"Using configured device {preferred_device}: {device_info['name']}")
                return preferred_device
            else:
                print(f"WARNING: Device {preferred_device} has no input channels, searching for alternative...")
        except Exception as e:
            print(f"WARNING: Could not use device {preferred_device}: {e}")
            print("Searching for alternative device...")

    print("Searching for audio loopback device...")

    # Try to find WASAPI loopback device
    for i in range(audio.get_device_count()):
        device_info = audio.get_device_info_by_index(i)
        device_name = device_info.get('name', '').lower()

        # Look for WASAPI loopback indicators
        if 'wasapi' in device_name and 'loopback' in device_name:
            print(f"Found WASAPI loopback device: {device_info['name']}")
            return i

        # Alternative: Stereo Mix
        if 'stereo mix' in device_name:
            print(f"Found Stereo Mix device: {device_info['name']}")
            return i

        # Alternative: CABLE Output (VB-Audio)
        if 'cable output' in device_name:
            print(f"Found VB-Audio Cable device: {device_info['name']}")
            return i

    # If not found, list all available devices to help user
    print("\nWASAPI loopback device not found. Available devices:")
    for i in range(audio.get_device_count()):
        device_info = audio.get_device_info_by_index(i)
        print(f"  [{i}] {device_info['name']} (inputs: {device_info['maxInputChannels']})")

    return None


class AudioCapture:
    """
    Threaded audio capture using Windows WASAPI loopback.
    Captures system output audio and provides chunks via queue.
    """

    def __init__(self,
                 sample_rate: int = 16000,
                 chunk_duration: float = 5.0,
                 overlap: float = 1.0,
                 preferred_device: Optional[int] = None):
        """
        Initialize audio capture.

        Args:
            sample_rate: Recording sample rate in Hz (16000 for Whisper)
            chunk_duration: Duration of each audio chunk in seconds
            overlap: Overlap between chunks in seconds (for context)
            preferred_device: Optional device index to use (from config)
        """
        self.sample_rate = sample_rate
        self.chunk_duration = chunk_duration
        self.overlap = overlap
        self.chunk_size = int(sample_rate * chunk_duration)
        self.overlap_size = int(sample_rate * overlap)
        self.preferred_device = preferred_device

        self.audio = pyaudio.PyAudio()
        self.device_index = None
        self.stream = None

        self.recording_thread = None
        self.stop_event = threading.Event()
        self.audio_queue = queue.Queue()

        # Store all recorded audio for final file
        self.recorded_frames = []
        self.lock = threading.Lock()

    def initialize(self) -> bool:
        """
        Initialize audio device and check if ready to record.

        Returns:
            True if initialization successful, False otherwise
        """
        # Find loopback device (use preferred device from config if provided)
        self.device_index = find_loopback_device(self.audio, self.preferred_device)

        if self.device_index is None:
            print("\nERROR: Cannot find audio loopback device.")
            print("\nTroubleshooting:")
            print("1. Enable 'Stereo Mix' in Windows Sound Settings:")
            print("   - Right-click speaker icon in taskbar")
            print("   - Select 'Sounds' -> 'Recording' tab")
            print("   - Right-click empty area -> 'Show Disabled Devices'")
            print("   - Right-click 'Stereo Mix' -> 'Enable'")
            print("\n2. Ensure audio is playing (e.g., play YouTube video)")
            print("\n3. Run this script as Administrator")
            return False

        return True

    def start_recording(self) -> bool:
        """
        Start recording in background thread.

        Returns:
            True if started successfully, False otherwise
        """
        if self.stream is not None:
            print("Recording already in progress")
            return False

        if not self.initialize():
            return False

        try:
            # Open audio stream with WASAPI loopback
            device_info = self.audio.get_device_info_by_index(self.device_index)

            # Determine number of channels
            channels = min(2, int(device_info['maxInputChannels']))

            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=channels,
                rate=self.sample_rate,
                input=True,
                input_device_index=self.device_index,
                frames_per_buffer=1024,
                stream_callback=None
            )

            # Reset state
            self.stop_event.clear()
            self.recorded_frames = []

            # Start recording thread
            self.recording_thread = threading.Thread(target=self._recording_loop, daemon=True)
            self.recording_thread.start()

            print(f"Recording started (device: {device_info['name']})")
            return True

        except Exception as e:
            print(f"Error starting recording: {e}")
            if self.stream:
                self.stream.close()
                self.stream = None
            return False

    def _recording_loop(self):
        """
        Main recording loop (runs in background thread).
        Reads audio and pushes chunks to queue.
        """
        buffer = []

        try:
            while not self.stop_event.is_set():
                # Read audio data
                data = self.stream.read(1024, exception_on_overflow=False)
                audio_array = np.frombuffer(data, dtype=np.int16)

                # Convert stereo to mono if needed
                if self.stream._channels == 2:
                    audio_array = audio_array.reshape(-1, 2).mean(axis=1).astype(np.int16)

                # Add to buffer and all recorded frames
                buffer.extend(audio_array)

                with self.lock:
                    self.recorded_frames.extend(audio_array)

                # When buffer reaches chunk size, push to queue
                while len(buffer) >= self.chunk_size:
                    chunk = np.array(buffer[:self.chunk_size], dtype=np.int16)
                    self.audio_queue.put(chunk)

                    # Keep overlap for next chunk (for context)
                    buffer = buffer[self.chunk_size - self.overlap_size:]

            # Push remaining audio as final chunk
            if len(buffer) > 0:
                chunk = np.array(buffer, dtype=np.int16)
                self.audio_queue.put(chunk)

        except Exception as e:
            print(f"Error in recording loop: {e}")
        finally:
            # Signal end of recording
            self.audio_queue.put(None)

    def stop_recording(self):
        """
        Stop recording and clean up.
        """
        if self.stream is None:
            print("No recording in progress")
            return

        print("Stopping recording...")
        self.stop_event.set()

        # Wait for recording thread to finish
        if self.recording_thread:
            self.recording_thread.join(timeout=5.0)

        # Close stream
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

        print("Recording stopped")

    def get_audio_chunk(self, timeout: float = 1.0) -> Optional[np.ndarray]:
        """
        Get next audio chunk from queue (blocking with timeout).

        Args:
            timeout: Maximum time to wait for chunk in seconds

        Returns:
            Audio chunk as numpy array, or None if recording stopped
        """
        try:
            chunk = self.audio_queue.get(timeout=timeout)
            return chunk
        except queue.Empty:
            return None

    def save_audio(self, filepath: str):
        """
        Save all recorded audio to WAV file.

        Args:
            filepath: Path to save WAV file
        """
        with self.lock:
            if len(self.recorded_frames) == 0:
                print("No audio to save")
                return

            audio_data = np.array(self.recorded_frames, dtype=np.int16)

        # Save as WAV file
        with wave.open(filepath, 'wb') as wf:
            wf.setnchannels(1)  # Mono
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(self.sample_rate)
            wf.writeframes(audio_data.tobytes())

        duration = len(audio_data) / self.sample_rate
        print(f"Audio saved to {filepath} ({duration:.1f} seconds)")

    def cleanup(self):
        """
        Clean up audio resources.
        """
        self.stop_recording()
        self.audio.terminate()


# Test function
if __name__ == "__main__":
    print("Audio Capture Test")
    print("This will record system audio for 10 seconds.")
    print("Play some audio (YouTube, etc.) to test.\n")

    capture = AudioCapture()

    if capture.start_recording():
        import time

        print("Recording for 10 seconds...")
        chunks_received = 0

        start_time = time.time()
        while time.time() - start_time < 10:
            chunk = capture.get_audio_chunk(timeout=1.0)
            if chunk is not None:
                chunks_received += 1
                print(f"Received chunk {chunks_received} ({len(chunk)} samples)")

        capture.stop_recording()
        capture.save_audio("test_recording.wav")
        capture.cleanup()

        print(f"\nTest complete! Check test_recording.wav")
    else:
        print("Failed to start recording")
        capture.cleanup()
