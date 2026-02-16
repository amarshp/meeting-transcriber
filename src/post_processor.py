"""
Post-processing CLI for speaker identification and mapping.
Interactive interface to map detected speakers to real names.
"""

from prompt_toolkit import prompt
from prompt_toolkit.validation import Validator, ValidationError
from typing import Dict, List
import re


class NotEmptyValidator(Validator):
    """Validator to ensure input is not empty."""

    def validate(self, document):
        if not document.text.strip():
            raise ValidationError(message="Input cannot be empty")


class PostProcessor:
    """
    Interactive CLI for post-processing meeting transcripts.
    Helps identify speakers and map them to real names.
    """

    def __init__(self):
        self.speaker_map: Dict[str, str] = {}

    def identify_speakers(self,
                          diarized_transcript: List,
                          speaker_stats: Dict[str, Dict]) -> Dict[str, str]:
        """
        Interactive speaker identification workflow.

        Args:
            diarized_transcript: List of DiarizedTranscript objects
            speaker_stats: Dictionary with speaker statistics

        Returns:
            Dictionary mapping original speaker labels to real names
        """
        # Get unique speakers
        speakers = sorted(set(seg.speaker for seg in diarized_transcript))

        print("\n" + "=" * 60)
        print("SPEAKER IDENTIFICATION")
        print("=" * 60)
        print(f"\nDetected {len(speakers)} speaker(s) in the meeting.")
        print("Please help identify each speaker by reviewing sample text.\n")

        # Collect speaker samples
        speaker_samples = self._extract_speaker_samples(diarized_transcript)

        # Interactive identification for each speaker
        for i, speaker in enumerate(speakers, 1):
            print(f"\n{'─' * 60}")
            print(f"SPEAKER {i} of {len(speakers)}: {speaker}")
            print(f"{'─' * 60}")

            # Show statistics
            stats = speaker_stats.get(speaker, {})
            total_time = stats.get("total_time", 0)
            num_segments = stats.get("num_segments", 0)

            print(f"Speaking time: {self._format_duration(total_time)}")
            print(f"Number of segments: {num_segments}")

            # Show sample transcript
            sample = speaker_samples.get(speaker, "No sample available")
            print(f"\nSample transcript:")
            print(f"  \"{self._truncate_text(sample, 300)}\"")

            # Get name from user
            print(f"\nWhat is the name of this speaker?")

            try:
                name = prompt(
                    f"{speaker} -> ",
                    validator=NotEmptyValidator()
                ).strip()

                self.speaker_map[speaker] = name
                print(f"✓ Mapped {speaker} to '{name}'")

            except KeyboardInterrupt:
                print("\n\nIdentification cancelled.")
                return {}

        # Confirmation
        print(f"\n{'=' * 60}")
        print("SPEAKER MAPPING SUMMARY")
        print(f"{'=' * 60}")

        for speaker, name in self.speaker_map.items():
            stats = speaker_stats.get(speaker, {})
            total_time = stats.get("total_time", 0)
            print(f"{speaker:20s} -> {name:30s} ({self._format_duration(total_time)})")

        print(f"\n{'=' * 60}\n")

        return self.speaker_map

    def collect_meeting_name(self) -> str:
        """
        Prompt user for meeting name.

        Returns:
            Meeting name string
        """
        print("\n" + "=" * 60)
        print("MEETING INFORMATION")
        print("=" * 60)

        try:
            meeting_name = prompt(
                "\nEnter meeting name: ",
                validator=NotEmptyValidator()
            ).strip()

            return meeting_name

        except KeyboardInterrupt:
            print("\n\nCancelled.")
            return "Unnamed Meeting"

    def apply_speaker_mapping(self,
                               diarized_transcript: List,
                               speaker_map: Dict[str, str]) -> List:
        """
        Apply speaker name mapping to transcript.

        Args:
            diarized_transcript: List of DiarizedTranscript objects
            speaker_map: Dictionary mapping speaker labels to real names

        Returns:
            Transcript with updated speaker names
        """
        for segment in diarized_transcript:
            if segment.speaker in speaker_map:
                segment.speaker = speaker_map[segment.speaker]

        return diarized_transcript

    @staticmethod
    def _extract_speaker_samples(diarized_transcript: List,
                                  sample_duration: float = 15.0) -> Dict[str, str]:
        """
        Extract sample text for each speaker.

        Args:
            diarized_transcript: List of DiarizedTranscript objects
            sample_duration: Target duration in seconds

        Returns:
            Dictionary mapping speaker to sample text
        """
        speaker_samples = {}
        speaker_durations = {}

        for segment in diarized_transcript:
            speaker = segment.speaker

            if speaker not in speaker_samples:
                speaker_samples[speaker] = []
                speaker_durations[speaker] = 0.0

            # Add text if we haven't reached sample duration yet
            if speaker_durations[speaker] < sample_duration:
                speaker_samples[speaker].append(segment.text)
                speaker_durations[speaker] += (segment.end - segment.start)

        # Join text segments
        return {
            speaker: " ".join(texts)
            for speaker, texts in speaker_samples.items()
        }

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """
        Format duration as human-readable string.

        Args:
            seconds: Duration in seconds

        Returns:
            Formatted string (e.g., "2m 15s")
        """
        minutes = int(seconds // 60)
        secs = int(seconds % 60)

        if minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"

    @staticmethod
    def _truncate_text(text: str, max_length: int = 300) -> str:
        """
        Truncate text to maximum length.

        Args:
            text: Text to truncate
            max_length: Maximum length

        Returns:
            Truncated text with ellipsis if needed
        """
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."


# Test function
if __name__ == "__main__":
    print("Post-Processor Test")
    print("This will test the interactive speaker identification.\n")

    # Create mock data
    class MockSegment:
        def __init__(self, start, end, text, speaker):
            self.start = start
            self.end = end
            self.text = text
            self.speaker = speaker

    mock_transcript = [
        MockSegment(0, 5, "Hello everyone, let's start the meeting.", "SPEAKER_00"),
        MockSegment(5, 10, "Thanks for joining. I'll share my screen.", "SPEAKER_00"),
        MockSegment(10, 15, "Good morning. I wanted to discuss the project.", "SPEAKER_01"),
        MockSegment(15, 20, "Yes, I agree. We should review the timeline.", "SPEAKER_01"),
    ]

    mock_stats = {
        "SPEAKER_00": {"total_time": 10, "num_segments": 2},
        "SPEAKER_01": {"total_time": 10, "num_segments": 2}
    }

    # Run interactive identification
    processor = PostProcessor()

    try:
        speaker_map = processor.identify_speakers(mock_transcript, mock_stats)

        if speaker_map:
            print("\nMapping complete!")
            updated_transcript = processor.apply_speaker_mapping(mock_transcript, speaker_map)

            print("\nUpdated transcript:")
            for seg in updated_transcript:
                print(f"[{seg.start:.0f}s] {seg.speaker}: {seg.text}")

    except Exception as e:
        print(f"Error: {e}")
