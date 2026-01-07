"""
Format Exporter
Exports videos to different platform formats (TikTok, Reels, Shorts)
"""

from pathlib import Path
from typing import Dict, List, Optional

from .ffmpeg_processor import FFmpegProcessor
from .video_cropper import VideoCropper
from .subtitle_generator import SubtitleGenerator
from config.settings import get_settings
from config.constants import PLATFORM_SPECS
from utils.logger import get_logger
from utils.helpers import generate_id, timestamp_iso

logger = get_logger(__name__)
settings = get_settings()


class FormatExporter(FFmpegProcessor):
    """
    Exports videos to platform-specific formats
    Optimizes for each platform's requirements
    """
    
    def __init__(self):
        super().__init__()
        self.cropper = VideoCropper()
        self.subtitle_gen = SubtitleGenerator()
    
    def export_all_formats(
        self,
        video_path: str,
        platforms: List[str] = ["tiktok", "instagram", "youtube"],
        add_subtitles: bool = False
    ) -> Dict[str, str]:
        """Export video to all platform formats"""
        logger.info(f"Exporting to {len(platforms)} platform formats...")
        
        results = {}
        
        for platform in platforms:
            output = self.export_for_platform(
                video_path,
                platform,
                add_subtitles=add_subtitles
            )
            
            if output:
                results[platform] = output
                logger.success(f"✓ Exported for {platform}")
            else:
                logger.error(f"✗ Failed to export for {platform}")
        
        return results
    
    def export_for_platform(
        self,
        video_path: str,
        platform: str,
        add_subtitles: bool = False,
        add_watermark: bool = False,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Export video for specific platform"""
        logger.info(f"Exporting for {platform}...")
        
        platform = platform.lower()
        
        if platform == "tiktok":
            return self.export_for_tiktok(
                video_path,
                add_subtitles,
                add_watermark,
                output_path
            )
        elif platform == "instagram" or platform == "reels":
            return self.export_for_instagram_reels(
                video_path,
                add_subtitles,
                add_watermark,
                output_path
            )
        elif platform == "youtube" or platform == "shorts":
            return self.export_for_youtube_shorts(
                video_path,
                add_subtitles,
                add_watermark,
                output_path
            )
        else:
            logger.error(f"Unknown platform: {platform}")
            return None
    
    def export_for_tiktok(
        self,
        video_path: str,
        add_subtitles: bool = False,
        add_watermark: bool = False,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Export video optimized for TikTok"""
        logger.info("Exporting for TikTok...")
        
        specs = PLATFORM_SPECS["tiktok"]
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_tiktok.mp4"
            )
        
        # Step 1: Crop to 9:16
        cropped = self.cropper.crop_to_vertical(
            video_path,
            width=specs["resolution"][0],
            height=specs["resolution"][1]
        )
        
        if not cropped:
            logger.error("Failed to crop video")
            return None
        
        current_video = cropped
        
        # Step 2: Add subtitles if requested
        if add_subtitles:
            logger.info("Adding TikTok-style subtitles...")
            subtitled = self.subtitle_gen.create_word_by_word_subtitles(
                current_video,
                words_per_subtitle=2
            )
            if subtitled:
                current_video = subtitled
        
        # Step 3: Add watermark if requested
        if add_watermark:
            watermark_path = settings.paths.base_dir / "assets" / "watermark.png"
            if watermark_path.exists():
                watermarked = self.add_watermark(
                    current_video,
                    str(watermark_path),
                    position="bottom-right"
                )
                if watermarked:
                    current_video = watermarked
        
        # Step 4: Final optimization for TikTok
        options = [
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-profile:v", "high",
            "-level", "4.2",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-movflags", "+faststart",
            "-max_muxing_queue_size", "9999"
        ]
        
        # Check duration
        duration = self.get_duration(current_video)
        if duration > specs["max_duration"]:
            logger.warning(f"Video duration ({duration}s) exceeds TikTok max ({specs['max_duration']}s)")
        
        success = self.run_ffmpeg(current_video, output_path, options)
        
        # Cleanup intermediate files
        if current_video != video_path:
            Path(current_video).unlink()
        
        return output_path if success else None
    
    def export_for_instagram_reels(
        self,
        video_path: str,
        add_subtitles: bool = False,
        add_watermark: bool = False,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Export video optimized for Instagram Reels"""
        logger.info("Exporting for Instagram Reels...")
        
        specs = PLATFORM_SPECS["instagram_reels"]
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_reels.mp4"
            )
        
        # Step 1: Crop to 9:16
        cropped = self.cropper.crop_to_vertical(
            video_path,
            width=specs["resolution"][0],
            height=specs["resolution"][1]
        )
        
        if not cropped:
            return None
        
        current_video = cropped
        
        # Step 2: Add subtitles with Instagram style
        if add_subtitles:
            logger.info("Adding Instagram-style subtitles...")
            subtitled = self.subtitle_gen.add_subtitles_to_video(
                current_video,
                style="minimal"
            )
            if subtitled:
                current_video = subtitled
        
        # Step 3: Instagram-specific encoding
        options = [
            "-c:v", "libx264",
            "-preset", "slow",  # Better quality for Instagram
            "-crf", "18",  # Higher quality
            "-profile:v", "high",
            "-level", "4.2",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-ac", "2",
            "-movflags", "+faststart"
        ]
        
        # Check duration
        duration = self.get_duration(current_video)
        if duration > specs["max_duration"]:
            logger.warning(f"Video exceeds Instagram Reels max duration")
        
        success = self.run_ffmpeg(current_video, output_path, options)
        
        # Cleanup
        if current_video != video_path:
            Path(current_video).unlink()
        
        return output_path if success else None
    
    def export_for_youtube_shorts(
        self,
        video_path: str,
        add_subtitles: bool = False,
        add_watermark: bool = False,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Export video optimized for YouTube Shorts"""
        logger.info("Exporting for YouTube Shorts...")
        
        specs = PLATFORM_SPECS["youtube_shorts"]
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                settings.paths.rendered_dir / f"{video_file.stem}_shorts.mp4"
            )
        
        # Step 1: Crop to 9:16
        cropped = self.cropper.crop_to_vertical(
            video_path,
            width=specs["resolution"][0],
            height=specs["resolution"][1]
        )
        
        if not cropped:
            return None
        
        current_video = cropped
        
        # Step 2: Check and enforce 60s limit
        duration = self.get_duration(current_video)
        if duration > 60:
            logger.warning(f"Trimming video to 60s for YouTube Shorts")
            trimmed = self.trim_video(current_video, 0, 60)
            if trimmed:
                current_video = trimmed
        
        # Step 3: Add subtitles
        if add_subtitles:
            logger.info("Adding YouTube-style subtitles...")
            subtitled = self.subtitle_gen.add_subtitles_to_video(
                current_video,
                style="default"
            )
            if subtitled:
                current_video = subtitled
        
        # Step 4: YouTube-optimized encoding
        options = [
            "-c:v", "libx264",
            "-preset", "slow",
            "-crf", "18",
            "-profile:v", "high",
            "-level", "4.2",
            "-pix_fmt", "yuv420p",
            "-bf", "2",  # B-frames for better compression
            "-g", "30",  # Keyframe interval
            "-c:a", "aac",
            "-b:a", "192k",  # Higher audio quality for YouTube
            "-ar", "48000",
            "-ac", "2",
            "-movflags", "+faststart"
        ]
        
        success = self.run_ffmpeg(current_video, output_path, options)
        
        # Cleanup
        if current_video != video_path:
            Path(current_video).unlink()
        
        return output_path if success else None
    
    def create_preview_grid(
        self,
        videos: List[str],
        output_path: Optional[str] = None,
        grid_size: str = "2x2"
    ) -> Optional[str]:
        """Create a grid preview of multiple videos"""
        logger.info(f"Creating {grid_size} preview grid...")
        
        if not output_path:
            output_path = str(
                settings.paths.rendered_dir / f"preview_grid_{generate_id()}.mp4"
            )
        
        # Parse grid size
        cols, rows = map(int, grid_size.split("x"))
        total_videos = cols * rows
        
        if len(videos) < total_videos:
            logger.warning(f"Not enough videos for {grid_size} grid")
            videos = videos + [videos[-1]] * (total_videos - len(videos))
        
        # Build complex filter for grid
        filter_parts = []
        
        # Scale all videos to same size
        cell_width = 540
        cell_height = 960
        
        for i in range(total_videos):
            filter_parts.append(f"[{i}:v]scale={cell_width}:{cell_height}[v{i}]")
        
        # Create grid layout
        if grid_size == "2x2":
            filter_parts.append(
                f"[v0][v1]hstack[top];"
                f"[v2][v3]hstack[bottom];"
                f"[top][bottom]vstack[out]"
            )
        elif grid_size == "3x3":
            filter_parts.append(
                f"[v0][v1][v2]hstack=3[top];"
                f"[v3][v4][v5]hstack=3[mid];"
                f"[v6][v7][v8]hstack=3[bottom];"
                f"[top][mid][bottom]vstack=3[out]"
            )
        else:
            # Generic grid
            for row in range(rows):
                start_idx = row * cols
                inputs = "".join([f"[v{i}]" for i in range(start_idx, start_idx + cols)])
                filter_parts.append(f"{inputs}hstack={cols}[row{row}]")
            
            row_inputs = "".join([f"[row{i}]" for i in range(rows)])
            filter_parts.append(f"{row_inputs}vstack={rows}[out]")
        
        filter_complex = ";".join(filter_parts)
        
        # Build command
        cmd = [self.ffmpeg_path, "-y"]
        
        # Add all input videos
        for video in videos[:total_videos]:
            cmd.extend(["-i", video])
        
        # Add filter and output options
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "23",
            "-an",  # No audio for preview
            output_path
        ])
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            logger.success(f"Preview grid created: {output_path}")
            return output_path
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to create preview grid: {e.stderr}")
            return None
    
    def add_music_to_video(
        self,
        video_path: str,
        music_path: str,
        output_path: Optional[str] = None,
        volume: float = 0.3
    ) -> Optional[str]:
        """Add background music to video"""
        logger.info("Adding background music...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_music.mp4"
            )
        
        # Get video duration
        video_duration = self.get_duration(video_path)
        
        # Complex filter for mixing audio
        filter_complex = (
            f"[1:a]volume={volume}[music];"
            f"[0:a][music]amix=inputs=2:duration=shortest[out]"
        )
        
        options = [
            "-i", music_path,
            "-filter_complex", filter_complex,
            "-map", "0:v",
            "-map", "[out]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "128k",
            "-shortest"  # End when shortest input ends
        ]
        
        success = self.run_ffmpeg(video_path, output_path, options)
        
        return output_path if success else None
    
    def optimize_for_size(
        self,
        video_path: str,
        target_size_mb: float = 50,
        output_path: Optional[str] = None
    ) -> Optional[str]:
        """Optimize video to target file size"""
        logger.info(f"Optimizing video to {target_size_mb}MB...")
        
        if not output_path:
            video_file = Path(video_path)
            output_path = str(
                video_file.parent / f"{video_file.stem}_optimized.mp4"
            )
        
        # Calculate target bitrate
        duration = self.get_duration(video_path)
        if duration == 0:
            logger.error("Cannot get video duration")
            return None
        
        # Target bitrate in kbps (accounting for audio)
        target_bitrate = int((target_size_mb * 8192) / duration - 128)  # -128 for audio
        
        if target_bitrate < 500:
            logger.warning(f"Target bitrate too low: {target_bitrate}kbps")
            target_bitrate = 500
        
        options = [
            "-c:v", "libx264",
            "-b:v", f"{target_bitrate}k",
            "-maxrate", f"{int(target_bitrate * 1.5)}k",
            "-bufsize", f"{int(target_bitrate * 2)}k",
            "-preset", "slow",
            "-c:a", "aac",
            "-b:a", "128k",
            "-pass", "2"  # Two-pass encoding for better quality
        ]
        
        # First pass
        pass1_options = options.copy()
        pass1_options[-1] = "1"
        pass1_options.extend(["-f", "null", "-"])
        
        logger.info("Running first pass...")
        self.run_ffmpeg(video_path, "-", pass1_options)
        
        # Second pass
        logger.info("Running second pass...")
        success = self.run_ffmpeg(video_path, output_path, options)
        
        # Check final size
        if success:
            final_size = Path(output_path).stat().st_size / (1024 * 1024)
            logger.info(f"Final size: {final_size:.2f}MB (target: {target_size_mb}MB)")
        
        return output_path if success else None