"""
Subtitle Generator
Generates and adds subtitles to videos using Whisper or other STT
"""

import os
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import timedelta

from .ffmpeg_processor import FFmpegProcessor
from config.settings import get_settings
from config.constants import SUBTITLE_STYLES
from utils.logger import get_logger
from utils.helpers import generate_id, timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class SubtitleGenerator(FFmpegProcessor):
    """
    Generates and adds subtitles to videos
    Uses Whisper for speech-to-text
    """
    
    def __init__(self):
        super().__init__()
        self.whisper_model = None
    
    def load_whisper_model(self, model_size: str = "base"):
        """Load Whisper model for transcription"""
        try:
            import whisper
            
            logger.info(f"Loading Whisper model: {model_size}")
            self.whisper_model = whisper.load_model(model_size)
            logger.success("Whisper model loaded")
            
        except ImportError:
            logger.error("Whisper not installed. Run: pip install openai-whisper")
            raise
    
    def transcribe_audio(
        self,
        audio_path: str,
        language: str = "en"
    ) -> Dict[str, Any]:
        """Transcribe audio using Whisper"""
        if not self.whisper_model:
            self.load_whisper_model()
        
        logger.info(f"Transcribing audio: {audio_path}")
        
        try:
            result = self.whisper_model.transcribe(
                audio_path,
                language=language,
                task="transcribe",
                verbose=False
            )
            
            logger.success(f"Transcription complete: {len(result['segments'])} segments")
            return result
            
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return {"text": "", "segments": []}
    
    def generate_subtitles(
        self,
        video_path: str,
        output_format: str = "srt",
        language: str = "en",
        max_line_length: int = 35
    ) -> Optional[str]:
        """Generate subtitle file from video"""
        logger.info(f"Generating {output_format} subtitles for {video_path}")
        
        # Extract audio first
        audio_path = self.extract_audio(video_path)
        if not audio_path:
            logger.error("Failed to extract audio")
            return None
        
        # Transcribe
        transcription = self.transcribe_audio(audio_path, language)
        
        if not transcription.get("segments"):
            logger.error("No segments in transcription")
            return None
        
        # Generate subtitle file
        video_file = Path(video_path)
        subtitle_path = str(video_file.with_suffix(f".{output_format}"))
        
        if output_format == "srt":
            self._write_srt(transcription["segments"], subtitle_path, max_line_length)
        elif output_format == "vtt":
            self._write_vtt(transcription["segments"], subtitle_path, max_line_length)
        elif output_format == "ass":
            self._write_ass(transcription["segments"], subtitle_path, max_line_length)
        else:
            logger.error(f"Unsupported subtitle format: {output_format}")
            return None
        
        # Cleanup audio
        Path(audio_path).unlink()
        
        logger.success(f"Subtitles saved: {subtitle_path}")
        return subtitle_path
    
    def _write_srt(
        self,
        segments: List[Dict],
        output_path: str,
        max_line_length: int
    ):
        """Write SRT subtitle file"""
        with open(output_path, "w", encoding="utf-8") as f:
            for i, segment in enumerate(segments, 1):
                start = self._format_timestamp(segment["start"], "srt")
                end = self._format_timestamp(segment["end"], "srt")
                text = self._wrap_text(segment["text"].strip(), max_line_length)
                
                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
    
    def _write_vtt(
        self,
        segments: List[Dict],
        output_path: str,
        max_line_length: int
    ):
        """Write WebVTT subtitle file"""
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")
            
            for segment in segments:
                start = self._format_timestamp(segment["start"], "vtt")
                end = self._format_timestamp(segment["end"], "vtt")
                text = self._wrap_text(segment["text"].strip(), max_line_length)
                
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
    
    def _write_ass(
        self,
        segments: List[Dict],
        output_path: str,
        max_line_length: int
    ):
        """Write ASS/SSA subtitle file with styling"""
        with open(output_path, "w", encoding="utf-8") as f:
            # Write header
            f.write("[Script Info]\n")
            f.write("Title: Generated Subtitles\n")
            f.write("ScriptType: v4.00+\n")
            f.write("Collisions: Normal\n")
            f.write("Timer: 100.0000\n\n")
            
            # Write styles
            f.write("[V4+ Styles]\n")
            f.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
            f.write("Style: Default,Arial,24,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,2,1,2,10,10,10,1\n\n")
            
            # Write events
            f.write("[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            
            for segment in segments:
                start = self._format_timestamp(segment["start"], "ass")
                end = self._format_timestamp(segment["end"], "ass")
                text = self._wrap_text(segment["text"].strip(), max_line_length)
                text = text.replace("\n", "\\N")  # ASS line break
                
                f.write(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}\n")
    
    def _format_timestamp(self, seconds: float, format_type: str) -> str:
        """Format timestamp for different subtitle formats"""
        td = timedelta(seconds=seconds)
        hours = int(td.total_seconds() // 3600)
        minutes = int((td.total_seconds() % 3600) // 60)
        secs = td.total_seconds() % 60
        
        if format_type == "srt":
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}".replace(".", ",")
        elif format_type == "vtt":
            return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"
        elif format_type == "ass":
            return f"{hours}:{minutes:02d}:{secs:05.2f}"
        else:
            return f"{hours:02d}:{minutes:02d}:{int(secs):02d}"
    
    def _wrap_text(self, text: str, max_length: int) -> str:
        """Wrap text to max line length"""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            word_length = len(word)
            
            if current_length + word_length + len(current_line) <= max_length:
                current_line.append(word)
                current_length += word_length
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                current_line = [word]
                current_length = word_length
        
        if current_line:
            lines.append(" ".join(current_line))
        
        return "\n".join(lines)
    
    def add_subtitles_to_video(
        self,
        video_path: str,
        subtitle_path: Optional[str] = None,
        style: str = "default",
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Add subtitles to video (hardcoded)"""
        logger.info(f"Adding subtitles to video with style: {style}")
        
        # Generate subtitles if not provided
        if not subtitle_path:
            subtitle_path = self.generate_subtitles(video_path)
            if not subtitle_path:
                logger.error("Failed to generate subtitles")
                return None
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_subtitled.mp4"
            )
        
        # Get style settings
        style_config = SUBTITLE_STYLES.get(style, SUBTITLE_STYLES["default"])
        
        # Build subtitle filter
        subtitle_filter = self._build_subtitle_filter(subtitle_path, style_config)
        
        options = [
            "-vf", subtitle_filter,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def _build_subtitle_filter(self, subtitle_path: str, style: Dict) -> str:
        """Build FFmpeg subtitle filter with styling"""
        font = style.get("font", "Arial")
        size = style.get("size", 24)
        color = style.get("color", "white")
        
        # Handle background color
        bg_color = style.get("bg_color", "black@0.7")
        if "@" in bg_color:
            bg_color, opacity = bg_color.split("@")
            bg_alpha = f"@{opacity}"
        else:
            bg_alpha = "@0.7"
        
        # Position
        position = style.get("position", "bottom")
        if position == "top":
            alignment = 6  # Top center
            margin_v = 20
        elif position == "center":
            alignment = 5  # Middle center
            margin_v = 0
        else:  # bottom
            alignment = 2  # Bottom center
            margin_v = 20
        
        # Build filter
        if subtitle_path.endswith(".ass"):
            # For ASS subtitles
            filter_str = f"ass={subtitle_path}"
        else:
            # For SRT/VTT with styling
            filter_str = (
                f"subtitles={subtitle_path}:"
                f"force_style='Fontname={font},Fontsize={size},"
                f"PrimaryColour=&H00{self._color_to_hex(color)},"
                f"BackColour=&H80{self._color_to_hex(bg_color)},"
                f"Alignment={alignment},MarginV={margin_v}'"
            )
        
        # Add stroke if specified
        if style.get("stroke_color"):
            stroke_color = style.get("stroke_color", "black")
            stroke_width = style.get("stroke_width", 2)
            filter_str += f",OutlineColour=&H00{self._color_to_hex(stroke_color)},Outline={stroke_width}"
        
        return filter_str
    
    def _color_to_hex(self, color: str) -> str:
        """Convert color name to BGR hex for ASS"""
        colors = {
            "white": "FFFFFF",
            "black": "000000",
            "red": "0000FF",
            "blue": "FF0000",
            "green": "00FF00",
            "yellow": "00FFFF",
        }
        return colors.get(color.lower(), "FFFFFF")
    
    def generate_animated_subtitles(
        self,
        video_path: str,
        animation_type: str = "fade",
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Generate animated subtitles (TikTok style)"""
        logger.info(f"Generating {animation_type} animated subtitles...")
        
        # First generate regular subtitles
        subtitle_path = self.generate_subtitles(video_path, output_format="ass")
        if not subtitle_path:
            return None
        
        # Modify ASS file for animation
        self._add_animation_to_ass(subtitle_path, animation_type)
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_animated_subs.mp4"
            )
        
        # Apply animated subtitles
        options = [
            "-vf", f"ass={subtitle_path}",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        # Cleanup
        Path(subtitle_path).unlink()
        
        return output_path if success else None
    
    def _add_animation_to_ass(self, ass_path: str, animation_type: str):
        """Add animation effects to ASS subtitle file"""
        with open(ass_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        # Find events section
        events_start = -1
        for i, line in enumerate(lines):
            if line.strip() == "[Events]":
                events_start = i + 2  # Skip format line
                break
        
        if events_start == -1:
            return
        
        # Apply animation to dialogue lines
        for i in range(events_start, len(lines)):
            if lines[i].startswith("Dialogue:"):
                parts = lines[i].split(",", 9)
                if len(parts) == 10:
                    text = parts[9].strip()
                    
                    # Add animation tags
                    if animation_type == "fade":
                        text = f"{{\\fad(200,200)}}{text}"
                    elif animation_type == "slide":
                        text = f"{{\\move(640,750,640,700)}}{text}"
                    elif animation_type == "typewriter":
                        text = f"{{\\k20}}{text}"
                    elif animation_type == "karaoke":
                        # Split words for karaoke effect
                        words = text.split()
                        text = "".join([f"{{\\k30}}{word} " for word in words])
                    
                    parts[9] = text + "\n"
                    lines[i] = ",".join(parts)
        
        # Write back
        with open(ass_path, "w", encoding="utf-8") as f:
            f.writelines(lines)
    
    def create_word_by_word_subtitles(
        self,
        video_path: str,
        words_per_subtitle: int = 3,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Create TikTok-style word-by-word subtitles"""
        logger.info("Creating word-by-word subtitles...")
        
        # Extract audio
        audio_path = self.extract_audio(video_path)
        if not audio_path:
            return None
        
        # Get word-level timestamps
        if not self.whisper_model:
            self.load_whisper_model()
        
        result = self.whisper_model.transcribe(
            audio_path,
            word_timestamps=True,
            verbose=False
        )
        
        # Create subtitle segments
        segments = []
        for segment in result.get("segments", []):
            words = segment.get("words", [])
            
            # Group words
            for i in range(0, len(words), words_per_subtitle):
                word_group = words[i:i+words_per_subtitle]
                if word_group:
                    text = " ".join([w["word"].strip() for w in word_group])
                    segments.append({
                        "start": word_group[0]["start"],
                        "end": word_group[-1]["end"],
                        "text": text
                    })
        
        # Write ASS file with styling
        video_file = Path(video_path)
        subtitle_path = str(video_file.with_suffix(".ass"))
        self._write_word_by_word_ass(segments, subtitle_path)
        
        if not output_path:
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_word_subs.mp4"
            )
        
        # Apply subtitles
        options = [
            "-vf", f"ass={subtitle_path}",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        # Cleanup
        Path(audio_path).unlink()
        Path(subtitle_path).unlink()
        
        return output_path if success else None
    
    def _write_word_by_word_ass(self, segments: List[Dict], output_path: str):
        """Write word-by-word ASS file with TikTok styling"""
        with open(output_path, "w", encoding="utf-8") as f:
            # Header
            f.write("[Script Info]\n")
            f.write("Title: Word by Word Subtitles\n")
            f.write("ScriptType: v4.00+\n\n")
            
            # TikTok-style
            f.write("[V4+ Styles]\n")
            f.write("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
            f.write("Style: TikTok,Montserrat,32,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,0,5,10,10,10,1\n\n")
            
            # Events
            f.write("[Events]\n")
            f.write("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
            
            for segment in segments:
                start = self._format_timestamp(segment["start"], "ass")
                end = self._format_timestamp(segment["end"], "ass")
                text = segment["text"].upper()  # TikTok often uses uppercase
                
                # Add pop animation
                text = f"{{\\fad(50,50)\\fscx120\\fscy120\\t(0,100,\\fscx100\\fscy100)}}{text}"
                
                f.write(f"Dialogue: 0,{start},{end},TikTok,,0,0,0,,{text}\n")