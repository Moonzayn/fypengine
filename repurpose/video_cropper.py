"""
Video Cropper
Crops videos to different aspect ratios (especially 9:16 for TikTok)
"""

from pathlib import Path
from typing import Optional, Tuple

from .ffmpeg_processor import FFmpegProcessor
from config.settings import get_settings
from config.constants import ASPECT_RATIOS
from utils.logger import get_logger
from utils.helpers import generate_id

logger = get_logger(__name__)
settings = get_settings()


class VideoCropper(FFmpegProcessor):
    """
    Video cropping utility
    Specialized for social media aspect ratios
    """
    
    def __init__(self):
        super().__init__()
    
    def crop_to_vertical(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        width: int = 1080,
        height: int = 1920
    ) -> Optional[str]:
        """Crop video to vertical 9:16 format"""
        logger.info(f"Cropping to vertical {width}x{height}...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_9x16.mp4"
            )
        
        # Get current dimensions
        current_width, current_height = self.get_resolution(video_path)
        
        # Calculate crop parameters
        target_ratio = width / height
        current_ratio = current_width / current_height
        
        if current_ratio > target_ratio:
            # Video is wider - crop sides
            crop_width = int(current_height * target_ratio)
            crop_height = current_height
            x_offset = (current_width - crop_width) // 2
            y_offset = 0
        else:
            # Video is taller - crop top/bottom
            crop_width = current_width
            crop_height = int(current_width / target_ratio)
            x_offset = 0
            y_offset = (current_height - crop_height) // 2
        
        # FFmpeg filter
        filter_complex = (
            f"crop={crop_width}:{crop_height}:{x_offset}:{y_offset},"
            f"scale={width}:{height}"
        )
        
        options = [
            "-vf", filter_complex,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def crop_to_square(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        size: int = 1080
    ) -> Optional[str]:
        """Crop video to square 1:1 format"""
        logger.info(f"Cropping to square {size}x{size}...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_1x1.mp4"
            )
        
        # Get current dimensions
        current_width, current_height = self.get_resolution(video_path)
        
        # Crop to smallest dimension
        crop_size = min(current_width, current_height)
        x_offset = (current_width - crop_size) // 2
        y_offset = (current_height - crop_size) // 2
        
        filter_complex = (
            f"crop={crop_size}:{crop_size}:{x_offset}:{y_offset},"
            f"scale={size}:{size}"
        )
        
        options = [
            "-vf", filter_complex,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def crop_to_horizontal(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        width: int = 1920,
        height: int = 1080
    ) -> Optional[str]:
        """Crop video to horizontal 16:9 format"""
        logger.info(f"Cropping to horizontal {width}x{height}...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_16x9.mp4"
            )
        
        # Get current dimensions
        current_width, current_height = self.get_resolution(video_path)
        
        # Calculate crop parameters
        target_ratio = width / height
        current_ratio = current_width / current_height
        
        if current_ratio > target_ratio:
            # Video is wider - crop sides
            crop_width = int(current_height * target_ratio)
            crop_height = current_height
            x_offset = (current_width - crop_width) // 2
            y_offset = 0
        else:
            # Video is taller - crop top/bottom
            crop_width = current_width
            crop_height = int(current_width / target_ratio)
            x_offset = 0
            y_offset = (current_height - crop_height) // 2
        
        filter_complex = (
            f"crop={crop_width}:{crop_height}:{x_offset}:{y_offset},"
            f"scale={width}:{height}"
        )
        
        options = [
            "-vf", filter_complex,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def auto_crop_smart(
        self,
        video_path: str,
        target_ratio: str = "9:16",
        focus: str = "center"
    ) -> Optional[str]:
        """Smart crop with face detection (if available) or focus point"""
        logger.info(f"Smart cropping to {target_ratio} (focus: {focus})...")
        
        # Parse ratio
        width_ratio, height_ratio = map(int, target_ratio.split(":"))
        
        # Get target dimensions
        target_width = 1080
        target_height = int(target_width * height_ratio / width_ratio)
        
        video_file = Path(video_path)
        output_path = str(
            settings.paths.rendered_dir / f"{video_file.stem}_smart_{target_ratio.replace(':', 'x')}.mp4"
        )
        
        # Get current dimensions
        current_width, current_height = self.get_resolution(video_path)
        
        # Calculate crop based on focus
        target_aspect = width_ratio / height_ratio
        current_aspect = current_width / current_height
        
        if current_aspect > target_aspect:
            # Wider - crop sides
            crop_width = int(current_height * target_aspect)
            crop_height = current_height
            
            # Focus positioning
            if focus == "left":
                x_offset = 0
            elif focus == "right":
                x_offset = current_width - crop_width
            else:  # center
                x_offset = (current_width - crop_width) // 2
            
            y_offset = 0
        else:
            # Taller - crop top/bottom
            crop_width = current_width
            crop_height = int(current_width / target_aspect)
            x_offset = 0
            
            # Focus positioning
            if focus == "top":
                y_offset = 0
            elif focus == "bottom":
                y_offset = current_height - crop_height
            else:  # center
                y_offset = (current_height - crop_height) // 2
        
        filter_complex = (
            f"crop={crop_width}:{crop_height}:{x_offset}:{y_offset},"
            f"scale={target_width}:{target_height}"
        )
        
        options = [
            "-vf", filter_complex,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def add_padding(
        self,
        video_path: str,
        target_ratio: str = "9:16",
        background_color: str = "black",
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Add padding instead of cropping (pillarbox/letterbox)"""
        logger.info(f"Adding padding to {target_ratio}...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_padded.mp4"
            )
        
        # Parse ratio
        width_ratio, height_ratio = map(int, target_ratio.split(":"))
        target_width = 1080
        target_height = int(target_width * height_ratio / width_ratio)
        
        filter_complex = (
            f"scale={target_width}:{target_height}:force_original_aspect_ratio=decrease,"
            f"pad={target_width}:{target_height}:(ow-iw)/2:(oh-ih)/2:color={background_color}"
        )
        
        options = [
            "-vf", filter_complex,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def crop_with_blur_background(
        self,
        video_path: str,
        target_ratio: str = "9:16",
        blur_amount: int = 20,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Crop with blurred background (Instagram style)"""
        logger.info(f"Cropping with blur background to {target_ratio}...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_blur_bg.mp4"
            )
        
        # Parse ratio
        width_ratio, height_ratio = map(int, target_ratio.split(":"))
        target_width = 1080
        target_height = int(target_width * height_ratio / width_ratio)
        
        # Complex filter: blur background + overlay original
        filter_complex = (
            f"[0:v]scale={target_width}:{target_height},boxblur={blur_amount}[bg];"
            f"[0:v]scale={target_width}:{target_height}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2"
        )
        
        options = [
            "-filter_complex", filter_complex,
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-c:a", "copy"
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None