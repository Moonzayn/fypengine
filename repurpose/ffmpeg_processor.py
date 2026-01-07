"""
FFmpeg Processor
Base class for all FFmpeg operations
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import json

from config.settings import get_settings
from utils.logger import get_logger
from utils.helpers import generate_id, timestamp_iso
from utils.validators import validate_video_file

logger = get_logger(__name__)
settings = get_settings()


class FFmpegProcessor:
    """
    Base FFmpeg processor with common operations
    """
    
    def __init__(self):
        self.ffmpeg_path = self._find_ffmpeg()
        self.ffprobe_path = self._find_ffprobe()
        
        if not self.ffmpeg_path:
            raise RuntimeError("FFmpeg not found. Please install FFmpeg.")
        
        logger.info(f"FFmpeg found: {self.ffmpeg_path}")
    
    def _find_ffmpeg(self) -> Optional[str]:
        """Find FFmpeg executable"""
        return shutil.which("ffmpeg")
    
    def _find_ffprobe(self) -> Optional[str]:
        """Find FFprobe executable"""
        return shutil.which("ffprobe")
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        """Get video metadata using ffprobe"""
        if not self.ffprobe_path:
            logger.warning("ffprobe not found, returning basic info")
            return {"path": video_path}
        
        cmd = [
            self.ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            video_path
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            data = json.loads(result.stdout)
            
            # Extract useful info
            video_info = {
                "path": video_path,
                "format": {},
                "video_stream": {},
                "audio_stream": {}
            }
            
            # Format info
            if "format" in data:
                fmt = data["format"]
                video_info["format"] = {
                    "duration": float(fmt.get("duration", 0)),
                    "size": int(fmt.get("size", 0)),
                    "bit_rate": int(fmt.get("bit_rate", 0)),
                    "format_name": fmt.get("format_name", "")
                }
            
            # Stream info
            for stream in data.get("streams", []):
                if stream.get("codec_type") == "video":
                    video_info["video_stream"] = {
                        "codec": stream.get("codec_name", ""),
                        "width": stream.get("width", 0),
                        "height": stream.get("height", 0),
                        "fps": self._parse_fps(stream.get("r_frame_rate", "30/1")),
                        "bit_rate": int(stream.get("bit_rate", 0))
                    }
                elif stream.get("codec_type") == "audio":
                    video_info["audio_stream"] = {
                        "codec": stream.get("codec_name", ""),
                        "sample_rate": int(stream.get("sample_rate", 0)),
                        "channels": stream.get("channels", 0)
                    }
            
            return video_info
            
        except subprocess.CalledProcessError as e:
            logger.error(f"ffprobe error: {e}")
            return {"path": video_path, "error": str(e)}
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            return {"path": video_path, "error": str(e)}
    
    def _parse_fps(self, fps_string: str) -> float:
        """Parse FPS from fraction string"""
        try:
            if "/" in fps_string:
                num, den = fps_string.split("/")
                return float(num) / float(den)
            return float(fps_string)
        except:
            return 30.0
    
    def run_ffmpeg(
        self,
        input_path: str,
        output_path: str,
        options: List[str],
        overwrite: bool = True
    ) -> bool:
        """Run FFmpeg command"""
        cmd = [self.ffmpeg_path]
        
        if overwrite:
            cmd.append("-y")
        
        cmd.extend(["-i", input_path])
        cmd.extend(options)
        cmd.append(output_path)
        
        logger.debug(f"Running FFmpeg: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            logger.success(f"FFmpeg completed: {output_path}")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg error: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"Error running FFmpeg: {e}")
            return False
    
    def extract_audio(
        self,
        video_path: str,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Extract audio from video"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(video_file.with_suffix(".mp3"))
        
        logger.info(f"Extracting audio from {video_path}...")
        
        options = [
            "-vn",  # No video
            "-acodec", "libmp3lame",
            "-q:a", "2"  # High quality
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def get_duration(self, video_path: str) -> float:
        """Get video duration in seconds"""
        info = self.get_video_info(video_path)
        return info.get("format", {}).get("duration", 0)
    
    def get_resolution(self, video_path: str) -> Tuple[int, int]:
        """Get video resolution (width, height)"""
        info = self.get_video_info(video_path)
        video_stream = info.get("video_stream", {})
        return (
            video_stream.get("width", 0),
            video_stream.get("height", 0)
        )
    
    def trim_video(
        self,
        video_path: str,
        start_time: float,
        end_time: float,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Trim video to specified time range"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_trimmed{video_file.suffix}"
            )
        
        logger.info(f"Trimming video from {start_time}s to {end_time}s...")
        
        duration = end_time - start_time
        
        options = [
            "-ss", str(start_time),
            "-t", str(duration),
            "-c", "copy"  # Copy without re-encoding
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def resize_video(
        self,
        video_path: str,
        width: int,
        height: int,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Resize video to specific dimensions"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_{width}x{height}{video_file.suffix}"
            )
        
        logger.info(f"Resizing video to {width}x{height}...")
        
        options = [
            "-vf", f"scale={width}:{height}",
            "-c:a", "copy"  # Copy audio without re-encoding
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def change_fps(
        self,
        video_path: str,
        fps: int,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Change video frame rate"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_{fps}fps{video_file.suffix}"
            )
        
        logger.info(f"Changing FPS to {fps}...")
        
        options = [
            "-r", str(fps),
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def add_watermark(
        self,
        video_path: str,
        watermark_path: str,
        position: str = "bottom-right",
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Add watermark to video"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_watermarked{video_file.suffix}"
            )
        
        logger.info(f"Adding watermark at {position}...")
        
        # Position mapping
        positions = {
            "top-left": "10:10",
            "top-right": "W-w-10:10",
            "bottom-left": "10:H-h-10",
            "bottom-right": "W-w-10:H-h-10",
            "center": "(W-w)/2:(H-h)/2"
        }
        
        pos = positions.get(position, positions["bottom-right"])
        
        options = [
            "-i", watermark_path,
            "-filter_complex", f"[0:v][1:v]overlay={pos}",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def concatenate_videos(
        self,
        video_paths: List[str],
        output_path: str
    ) -> bool:
        """Concatenate multiple videos"""
        logger.info(f"Concatenating {len(video_paths)} videos...")
        
        # Create concat file
        concat_file = Path(settings.paths.cache_dir) / f"concat_{generate_id()}.txt"
        
        with open(concat_file, "w") as f:
            for video in video_paths:
                f.write(f"file '{os.path.abspath(video)}'\n")
        
        options = [
            "-f", "concat",
            "-safe", "0",
            "-c", "copy"
        ]
        
        success = self.run_ffmpeg(str(concat_file), output_path, options)
        
        # Cleanup
        concat_file.unlink()
        
        return success
    
    def create_thumbnail(
        self,
        video_path: str,
        timestamp: float = 1.0,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Extract thumbnail from video at specified timestamp"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_thumb.jpg"
            )
        
        logger.info(f"Creating thumbnail at {timestamp}s...")
        
        options = [
            "-ss", str(timestamp),
            "-vframes", "1",
            "-q:v", "2"  # High quality
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def compress_video(
        self,
        video_path: str,
        crf: int = 28,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Compress video with CRF (0-51, lower = better quality)"""
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_compressed{video_file.suffix}"
            )
        
        logger.info(f"Compressing video (CRF={crf})...")
        
        options = [
            "-c:v", "libx264",
            "-crf", str(crf),
            "-preset", "medium",
            "-c:a", "aac",
            "-b:a", "128k"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None