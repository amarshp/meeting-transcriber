"""
File manager for saving meeting transcripts with proper formatting.
Creates dated folders and formatted transcript files.
"""

import os
import shutil
from datetime import datetime
from typing import List, Dict, Optional
import re


class FileManager:
    """
    Manages transcript file creation and formatting.
    Organizes files by date and provides multiple output formats.
    """

    def __init__(self, base_directory: str = "transcripts"):
        """
        Initialize file manager.

        Args:
            base_directory: Base directory for storing transcripts
        """
        self.base_directory = base_directory

    def create_dated_folder(self, date: Optional[datetime] = None) -> str:
        """
        Create folder for today's date (YYYY-MM-DD format).

        Args:
            date: Date to use (defaults to today)

        Returns:
            Path to created folder
        """
        if date is None:
            date = datetime.now()

        folder_name = date.strftime("%Y-%m-%d")
        folder_path = os.path.join(self.base_directory, folder_name)

        os.makedirs(folder_path, exist_ok=True)

        return folder_path

    def save_transcript(self,
                        meeting_name: str,
                        diarized_transcript: List,
                        total_duration: float,
                        format: str = "markdown",
                        include_timestamps: bool = True,
                        date: Optional[datetime] = None,
                        audio_src: Optional[str] = None) -> str:
        """
        Save formatted transcript to file.

        Args:
            meeting_name: Name of the meeting
            diarized_transcript: List of DiarizedTranscript objects
            total_duration: Total meeting duration in seconds
            format: Output format ('markdown' or 'txt')
            include_timestamps: Whether to include timestamps
            date: Meeting date (defaults to today)
            audio_src: Optional audio source file path

        Returns:
            Path to saved file
        """
        # Create dated folder, then meeting subfolder inside it
        dated_path = self.create_dated_folder(date)
        safe_name = self._sanitize_filename(meeting_name)
        meeting_folder = os.path.join(dated_path, safe_name)

        # Handle duplicate folder names
        counter = 1
        base_folder = meeting_folder
        while os.path.exists(meeting_folder):
            meeting_folder = f"{base_folder}_{counter}"
            counter += 1

        os.makedirs(meeting_folder, exist_ok=True)

        # Generate transcript filename
        extension = "md" if format == "markdown" else "txt"
        filename = f"{safe_name}.{extension}"
        filepath = os.path.join(meeting_folder, filename)

        # Format transcript
        if format == "markdown":
            content = self._format_markdown(
                meeting_name,
                diarized_transcript,
                total_duration,
                include_timestamps,
                date
            )
        else:
            content = self._format_text(
                meeting_name,
                diarized_transcript,
                total_duration,
                include_timestamps,
                date
            )

        # Write file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        # Move the recorded WAV into the meeting folder
        if audio_src:
            try:
                if os.path.exists(audio_src):
                    audio_dest = os.path.join(meeting_folder, f"{safe_name}.wav")
                    shutil.move(audio_src, audio_dest)
                    print(f"✓ Audio saved to: {audio_dest}")
                else:
                    print(f"Warning: audio source not found: {audio_src}")
            except Exception as e:
                print(f"Warning: failed to save audio file: {e}")

        print(f"\nTranscript saved to: {filepath}")
        return filepath

    def _format_markdown(self,
                         meeting_name: str,
                         diarized_transcript: List,
                         total_duration: float,
                         include_timestamps: bool,
                         date: Optional[datetime]) -> str:
        """
        Format transcript as Markdown.

        Returns:
            Formatted markdown content
        """
        if date is None:
            date = datetime.now()

        # Extract unique speakers
        speakers = sorted(set(seg.speaker for seg in diarized_transcript))

        lines = []

        # Header
        lines.append(f"# {meeting_name}")
        lines.append("")
        lines.append(f"**Date:** {date.strftime('%Y-%m-%d')}")
        lines.append(f"**Duration:** {self._format_duration(total_duration)}")
        lines.append(f"**Participants:** {', '.join(speakers)}")
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## Transcript")
        lines.append("")

        # Transcript content - group consecutive segments from the same speaker
        current_speaker = None
        group_texts = []
        group_start = None

        for segment in diarized_transcript:
            if segment.speaker != current_speaker:
                # Flush previous speaker group
                if current_speaker is not None and group_texts:
                    if include_timestamps:
                        timestamp = self._format_timestamp(group_start)
                        lines.append(f"**[{timestamp}] {current_speaker}:** {' '.join(group_texts)}")
                    else:
                        lines.append(f"**{current_speaker}:** {' '.join(group_texts)}")
                    lines.append("")

                current_speaker = segment.speaker
                group_texts = [segment.text]
                group_start = segment.start
            else:
                group_texts.append(segment.text)

        # Flush last speaker group
        if current_speaker is not None and group_texts:
            if include_timestamps:
                timestamp = self._format_timestamp(group_start)
                lines.append(f"**[{timestamp}] {current_speaker}:** {' '.join(group_texts)}")
            else:
                lines.append(f"**{current_speaker}:** {' '.join(group_texts)}")

        return "\n".join(lines)

    def _format_text(self,
                     meeting_name: str,
                     diarized_transcript: List,
                     total_duration: float,
                     include_timestamps: bool,
                     date: Optional[datetime]) -> str:
        """
        Format transcript as plain text.

        Returns:
            Formatted text content
        """
        if date is None:
            date = datetime.now()

        # Extract unique speakers
        speakers = sorted(set(seg.speaker for seg in diarized_transcript))

        lines = []

        # Header
        lines.append("=" * 60)
        lines.append(meeting_name.upper())
        lines.append("=" * 60)
        lines.append("")
        lines.append(f"Date:         {date.strftime('%Y-%m-%d')}")
        lines.append(f"Duration:     {self._format_duration(total_duration)}")
        lines.append(f"Participants: {', '.join(speakers)}")
        lines.append("")
        lines.append("-" * 60)
        lines.append("TRANSCRIPT")
        lines.append("-" * 60)
        lines.append("")

        # Transcript content - group consecutive segments from the same speaker
        current_speaker = None
        group_texts = []
        group_start = None

        for segment in diarized_transcript:
            if segment.speaker != current_speaker:
                # Flush previous speaker group
                if current_speaker is not None and group_texts:
                    if include_timestamps:
                        timestamp = self._format_timestamp(group_start)
                        lines.append(f"[{timestamp}] {current_speaker}: {' '.join(group_texts)}")
                    else:
                        lines.append(f"{current_speaker}: {' '.join(group_texts)}")
                    lines.append("")

                current_speaker = segment.speaker
                group_texts = [segment.text]
                group_start = segment.start
            else:
                group_texts.append(segment.text)

        # Flush last speaker group
        if current_speaker is not None and group_texts:
            if include_timestamps:
                timestamp = self._format_timestamp(group_start)
                lines.append(f"[{timestamp}] {current_speaker}: {' '.join(group_texts)}")
            else:
                lines.append(f"{current_speaker}: {' '.join(group_texts)}")

        return "\n".join(lines)

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """
        Sanitize filename by removing invalid characters.

        Args:
            filename: Original filename

        Returns:
            Sanitized filename
        """
        # Remove invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)

        # Replace spaces with underscores
        filename = filename.replace(' ', '_')

        # Limit length
        if len(filename) > 100:
            filename = filename[:100]

        return filename

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """
        Format seconds as HH:MM:SS or MM:SS.

        Args:
            seconds: Time in seconds

        Returns:
            Formatted timestamp
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """
        Format duration as human-readable string.

        Args:
            seconds: Duration in seconds

        Returns:
            Formatted string (e.g., "1 hour 23 minutes 45 seconds")
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        parts = []
        if hours > 0:
            parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
        if minutes > 0:
            parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
        if secs > 0 or not parts:
            parts.append(f"{secs} second{'s' if secs != 1 else ''}")

        return " ".join(parts)


# Test function
if __name__ == "__main__":
    print("File Manager Test")
    print("This will test transcript file creation.\n")

    # Create mock data
    class MockSegment:
        def __init__(self, start, end, text, speaker):
            self.start = start
            self.end = end
            self.text = text
            self.speaker = speaker

    mock_transcript = [
        MockSegment(0, 5, "Hello everyone, let's start the meeting.", "John Smith"),
        MockSegment(5, 10, "Thanks for joining. I'll share my screen.", "John Smith"),
        MockSegment(10, 15, "Good morning. I wanted to discuss the project.", "Sarah Johnson"),
        MockSegment(15, 20, "Yes, I agree. We should review the timeline.", "Sarah Johnson"),
        MockSegment(20, 25, "I have some concerns about the deadline.", "Mike Davis"),
    ]

    manager = FileManager()

    # Test markdown format
    print("Creating markdown transcript...")
    md_path = manager.save_transcript(
        meeting_name="Team Standup Meeting",
        diarized_transcript=mock_transcript,
        total_duration=25,
        format="markdown",
        include_timestamps=True
    )

    # Test text format
    print("\nCreating text transcript...")
    txt_path = manager.save_transcript(
        meeting_name="Team Standup Meeting",
        diarized_transcript=mock_transcript,
        total_duration=25,
        format="txt",
        include_timestamps=True
    )

    print("\nTest complete! Check the generated files.")
