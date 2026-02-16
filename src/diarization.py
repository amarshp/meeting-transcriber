"""
Speaker diarization module using pyannote.audio.
Identifies and separates different speakers in an audio file.

Uses the free open-source pyannote/speaker-diarization-3.1 model.
For production use, consider pyannoteAI (https://www.pyannote.ai/)
which offers faster and more accurate diarization.
"""

import warnings
# Suppress torchcodec warnings (non-critical, related to optional FFmpeg support)
warnings.filterwarnings('ignore', message='.*torchcodec.*')
warnings.filterwarnings('ignore', message='.*libtorchcodec.*')

from pyannote.audio import Pipeline
from typing import List, Dict, Tuple, Optional
import os


class SpeakerSegment:
    """Represents a speaker segment with timing information."""

    def __init__(self, start: float, end: float, speaker: str):
        self.start = start
        self.end = end
        self.speaker = speaker

    def __repr__(self):
        return f"[{self.start:.2f}s - {self.end:.2f}s] {self.speaker}"


class DiarizedTranscript:
    """Combined transcription with speaker information."""

    def __init__(self, start: float, end: float, text: str, speaker: str):
        self.start = start
        self.end = end
        self.text = text
        self.speaker = speaker

    def __repr__(self):
        return f"[{self.start:.2f}s] {self.speaker}: {self.text}"


class DiarizationEngine:
    """
    Speaker diarization engine using pyannote.audio.
    Identifies who spoke when in a recorded audio file.
    """

    def __init__(self, hf_token: Optional[str] = None):
        """
        Initialize diarization engine.

        Args:
            hf_token: HuggingFace access token (required for pyannote models)
        """
        self.hf_token = hf_token or os.environ.get("HF_TOKEN")
        self.pipeline = None

    def initialize(self) -> bool:
        """
        Load pyannote.audio diarization pipeline.

        Returns:
            True if successful, False otherwise
        """
        if not self.hf_token:
            print("ERROR: HuggingFace token not provided")
            print("\nTo use speaker diarization:")
            print("1. Create free account at https://huggingface.co/")
            print("2. Accept terms at https://huggingface.co/pyannote/speaker-diarization-3.1")
            print("3. Get token from https://huggingface.co/settings/tokens")
            print("4. Set environment variable: set HF_TOKEN=your_token")
            print("   OR add to config/config.yaml")
            return False

        print("Loading speaker diarization model...")

        try:
            self.pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                token=self.hf_token
            )

            # Move to GPU if available
            import torch
            if torch.cuda.is_available():
                self.pipeline.to(torch.device("cuda"))
                print("Diarization model loaded on GPU")
            else:
                print("Diarization model loaded on CPU")

            return True

        except Exception as e:
            print(f"Error loading diarization model: {e}")
            print("\nPossible issues:")
            print("- Invalid HuggingFace token")
            print("- Model terms not accepted on HuggingFace")
            print("- Network connectivity issues")
            return False

    def diarize_audio(self,
                      audio_file: str,
                      min_speakers: int = 1,
                      max_speakers: int = 10) -> List[SpeakerSegment]:
        """
        Perform speaker diarization on audio file.

        Args:
            audio_file: Path to audio file (WAV format)
            min_speakers: Minimum number of speakers to detect
            max_speakers: Maximum number of speakers to detect

        Returns:
            List of speaker segments
        """
        if self.pipeline is None:
            print("ERROR: Pipeline not initialized. Call initialize() first.")
            return []

        print(f"Performing speaker diarization on {audio_file}...")

        try:
            # Load audio manually (pyannote's AudioDecoder requires FFmpeg which isn't available)
            import wave
            import torch
            import numpy as np

            # Read WAV file
            with wave.open(audio_file, 'rb') as wf:
                sample_rate = wf.getframerate()
                n_channels = wf.getnchannels()
                frames = wf.readframes(wf.getnframes())

                # Convert to numpy array
                audio_array = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

                # Handle stereo to mono conversion if needed
                if n_channels == 2:
                    audio_array = audio_array.reshape(-1, 2).mean(axis=1)

            # Convert to torch tensor in (channel, time) format
            waveform = torch.from_numpy(audio_array).unsqueeze(0)  # Add channel dimension

            # Create dictionary format pyannote expects
            audio_dict = {
                'waveform': waveform,
                'sample_rate': sample_rate
            }

            # Run diarization with preloaded audio
            diarization = self.pipeline(
                audio_dict,
                min_speakers=min_speakers,
                max_speakers=max_speakers
            )

            # Convert to our segment format
            segments = []

            # pyannote.audio 4.x returns DiarizeOutput dataclass;
            # extract the Annotation object from it
            annotation = diarization
            if hasattr(diarization, 'speaker_diarization'):
                annotation = diarization.speaker_diarization

            for turn, _, speaker in annotation.itertracks(yield_label=True):
                segment = SpeakerSegment(
                    start=turn.start,
                    end=turn.end,
                    speaker=speaker
                )
                segments.append(segment)

            # Sort by start time
            segments.sort(key=lambda s: s.start)

            num_speakers = len(set(s.speaker for s in segments))
            print(f"Diarization complete: detected {num_speakers} speaker(s)")

            return segments

        except Exception as e:
            print(f"Error during diarization: {e}")
            import traceback
            traceback.print_exc()
            return []

    def merge_with_transcript(self,
                              transcript_segments: List,
                              speaker_segments: List[SpeakerSegment]) -> List[DiarizedTranscript]:
        """
        Merge transcription segments with speaker diarization.

        Args:
            transcript_segments: List of TranscriptionSegment objects
            speaker_segments: List of SpeakerSegment objects

        Returns:
            List of DiarizedTranscript objects
        """
        if not speaker_segments:
            print("No speaker segments provided, using 'Unknown Speaker'")
            return [
                DiarizedTranscript(seg.start, seg.end, seg.text, "Unknown Speaker")
                for seg in transcript_segments
            ]

        merged = []

        for trans_seg in transcript_segments:
            # Find overlapping speaker segment
            speaker = self._find_speaker_at_time(
                (trans_seg.start + trans_seg.end) / 2,  # Use midpoint
                speaker_segments
            )

            merged_seg = DiarizedTranscript(
                start=trans_seg.start,
                end=trans_seg.end,
                text=trans_seg.text,
                speaker=speaker
            )
            merged.append(merged_seg)

        return merged

    @staticmethod
    def _find_speaker_at_time(time: float, speaker_segments: List[SpeakerSegment]) -> str:
        """
        Find which speaker is active at a given time.

        Args:
            time: Time in seconds
            speaker_segments: List of speaker segments

        Returns:
            Speaker label
        """
        for segment in speaker_segments:
            if segment.start <= time <= segment.end:
                return segment.speaker

        # If no exact match, find closest segment
        closest = min(speaker_segments,
                      key=lambda s: min(abs(s.start - time), abs(s.end - time)))
        return closest.speaker

    def get_speaker_samples(self,
                            diarized_transcript: List[DiarizedTranscript],
                            sample_duration: float = 10.0) -> Dict[str, str]:
        """
        Extract sample text for each speaker (for identification UI).

        Args:
            diarized_transcript: List of diarized transcript segments
            sample_duration: Target duration of sample in seconds

        Returns:
            Dictionary mapping speaker label to sample text
        """
        speaker_samples = {}

        # Group segments by speaker
        speaker_segments = {}
        for seg in diarized_transcript:
            if seg.speaker not in speaker_segments:
                speaker_segments[seg.speaker] = []
            speaker_segments[seg.speaker].append(seg)

        # Get sample for each speaker
        for speaker, segments in speaker_segments.items():
            # Collect text until we reach sample duration
            sample_text = []
            duration = 0.0

            for seg in segments:
                sample_text.append(seg.text)
                duration += (seg.end - seg.start)

                if duration >= sample_duration:
                    break

            speaker_samples[speaker] = " ".join(sample_text)

        return speaker_samples

    def get_speaker_statistics(self,
                                speaker_segments: List[SpeakerSegment]) -> Dict[str, Dict]:
        """
        Get speaking time statistics for each speaker.

        Args:
            speaker_segments: List of speaker segments

        Returns:
            Dictionary with speaker stats
        """
        stats = {}

        for segment in speaker_segments:
            if segment.speaker not in stats:
                stats[segment.speaker] = {
                    "total_time": 0.0,
                    "num_segments": 0,
                    "first_appearance": segment.start,
                    "last_appearance": segment.end
                }

            stats[segment.speaker]["total_time"] += (segment.end - segment.start)
            stats[segment.speaker]["num_segments"] += 1
            stats[segment.speaker]["last_appearance"] = max(
                stats[segment.speaker]["last_appearance"],
                segment.end
            )

        return stats


# Test function
if __name__ == "__main__":
    print("Diarization Engine Test")
    print("This will test the diarization engine.\n")

    # Check for HF token
    hf_token = os.environ.get("HF_TOKEN")
    if not hf_token:
        print("ERROR: HF_TOKEN environment variable not set")
        print("Set it with: set HF_TOKEN=your_token")
        exit(1)

    engine = DiarizationEngine(hf_token=hf_token)

    if engine.initialize():
        print("\nDiarization engine initialized successfully")
        print("To test with actual audio, provide a WAV file path")

        # Example usage (would need real audio file):
        # segments = engine.diarize_audio("path/to/audio.wav")
        # for seg in segments:
        #     print(seg)
    else:
        print("Failed to initialize diarization engine")
