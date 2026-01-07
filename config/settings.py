"""
Application Settings and Configuration
"""

import os
from pathlib import Path
from typing import Optional, Literal
from pydantic import BaseModel, Field
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class AISettings(BaseModel):
    """AI Provider Settings"""
    provider: Literal["openai", "anthropic", "google"] = Field(
        default="openai",
        description="AI provider to use"
    )
    
    # OpenAI
    openai_api_key: Optional[str] = Field(default=None)
    openai_model: str = Field(default="gpt-4-turbo-preview")
    openai_max_tokens: int = Field(default=4096)
    openai_temperature: float = Field(default=0.7)
    
    # Anthropic
    anthropic_api_key: Optional[str] = Field(default=None)
    anthropic_model: str = Field(default="claude-3-sonnet-20240229")
    
    # Google
    google_api_key: Optional[str] = Field(default=None)
    google_model: str = Field(default="gemini-pro")


class TikTokSettings(BaseModel):
    """TikTok Configuration"""
    session_id: Optional[str] = Field(default=None)
    username: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None)
    
    # Scraping
    max_videos_per_scrape: int = Field(default=50)
    max_hashtags: int = Field(default=30)
    max_sounds: int = Field(default=20)
    max_competitors: int = Field(default=10)
    
    # Rate limiting
    request_delay: float = Field(default=2.0)
    max_concurrent: int = Field(default=5)


class InstagramSettings(BaseModel):
    """Instagram Configuration"""
    username: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None)
    

class YouTubeSettings(BaseModel):
    """YouTube Configuration"""
    client_id: Optional[str] = Field(default=None)
    client_secret: Optional[str] = Field(default=None)
    refresh_token: Optional[str] = Field(default=None)


class VideoSettings(BaseModel):
    """Video Processing Settings"""
    default_quality: Literal["720p", "1080p", "4k"] = Field(default="1080p")
    default_fps: int = Field(default=30)
    default_bitrate: str = Field(default="8M")
    
    # Subtitle settings
    subtitle_font: str = Field(default="Arial")
    subtitle_size: int = Field(default=24)
    subtitle_color: str = Field(default="white")
    subtitle_bg_color: str = Field(default="black@0.7")
    subtitle_position: str = Field(default="bottom")
    
    # Output formats
    tiktok_resolution: tuple = Field(default=(1080, 1920))
    reels_resolution: tuple = Field(default=(1080, 1920))
    shorts_resolution: tuple = Field(default=(1080, 1920))


class ServerSettings(BaseModel):
    """API Server Settings"""
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    debug: bool = Field(default=True)
    reload: bool = Field(default=True)
    cors_origins: list = Field(default=["*"])


class ContentSettings(BaseModel):
    """Content Generation Settings"""
    default_niche: str = Field(default="entertainment")
    target_audience: str = Field(default="gen-z")
    content_language: str = Field(default="en")
    
    # Generation limits
    ideas_count: int = Field(default=30)
    scripts_per_batch: int = Field(default=10)
    hooks_per_idea: int = Field(default=5)
    hashtags_per_post: int = Field(default=5)
    
    # Script settings
    min_script_duration: int = Field(default=15)
    max_script_duration: int = Field(default=30)


class PathSettings(BaseModel):
    """File Path Settings"""
    base_dir: Path = Field(default=Path(__file__).parent.parent)
    
    # Data paths
    data_dir: Path = Field(default=None)
    trending_file: Path = Field(default=None)
    hashtags_file: Path = Field(default=None)
    sounds_file: Path = Field(default=None)
    competitors_file: Path = Field(default=None)
    cache_dir: Path = Field(default=None)
    
    # Output paths
    output_dir: Path = Field(default=None)
    scripts_dir: Path = Field(default=None)
    captions_dir: Path = Field(default=None)
    thumbnails_dir: Path = Field(default=None)
    ideas_dir: Path = Field(default=None)
    analysis_dir: Path = Field(default=None)
    rendered_dir: Path = Field(default=None)
    
    # Scheduler
    scheduler_file: Path = Field(default=None)
    
    def __init__(self, **data):
        super().__init__(**data)
        base = self.base_dir
        
        # Set data paths
        self.data_dir = base / "data"
        self.trending_file = self.data_dir / "trending.json"
        self.hashtags_file = self.data_dir / "hashtags.json"
        self.sounds_file = self.data_dir / "sounds.json"
        self.competitors_file = self.data_dir / "competitors.json"
        self.cache_dir = self.data_dir / "cache"
        
        # Set output paths
        self.output_dir = base / "output"
        self.scripts_dir = self.output_dir / "scripts"
        self.captions_dir = self.output_dir / "captions"
        self.thumbnails_dir = self.output_dir / "thumbnails"
        self.ideas_dir = self.output_dir / "ideas"
        self.analysis_dir = self.output_dir / "analysis"
        self.rendered_dir = self.output_dir / "rendered"
        
        # Scheduler
        self.scheduler_file = base / "scheduler" / "scheduler.json"


class Settings(BaseModel):
    """Main Settings Class"""
    
    ai: AISettings = Field(default_factory=AISettings)
    tiktok: TikTokSettings = Field(default_factory=TikTokSettings)
    instagram: InstagramSettings = Field(default_factory=InstagramSettings)
    youtube: YouTubeSettings = Field(default_factory=YouTubeSettings)
    video: VideoSettings = Field(default_factory=VideoSettings)
    server: ServerSettings = Field(default_factory=ServerSettings)
    content: ContentSettings = Field(default_factory=ContentSettings)
    paths: PathSettings = Field(default_factory=PathSettings)
    
    # Scraping intervals
    scrape_interval_minutes: int = Field(default=60)
    
    # Logging
    log_level: str = Field(default="INFO")
    log_file: str = Field(default="logs/app.log")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
    
    @classmethod
    def from_env(cls) -> "Settings":
        """Load settings from environment variables"""
        return cls(
            ai=AISettings(
                provider=os.getenv("AI_PROVIDER", "openai"),
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                openai_model=os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview"),
                anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
                anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-3-sonnet-20240229"),
                google_api_key=os.getenv("GOOGLE_API_KEY"),
                google_model=os.getenv("GOOGLE_MODEL", "gemini-pro"),
            ),
            tiktok=TikTokSettings(
                session_id=os.getenv("TIKTOK_SESSION_ID"),
                username=os.getenv("TIKTOK_USERNAME"),
                password=os.getenv("TIKTOK_PASSWORD"),
                request_delay=float(os.getenv("REQUEST_DELAY_SECONDS", "2")),
                max_concurrent=int(os.getenv("MAX_CONCURRENT_REQUESTS", "5")),
            ),
            instagram=InstagramSettings(
                username=os.getenv("INSTAGRAM_USERNAME"),
                password=os.getenv("INSTAGRAM_PASSWORD"),
            ),
            youtube=YouTubeSettings(
                client_id=os.getenv("YOUTUBE_CLIENT_ID"),
                client_secret=os.getenv("YOUTUBE_CLIENT_SECRET"),
            ),
            server=ServerSettings(
                host=os.getenv("API_HOST", "0.0.0.0"),
                port=int(os.getenv("API_PORT", "8000")),
                debug=os.getenv("DEBUG_MODE", "true").lower() == "true",
            ),
            content=ContentSettings(
                default_niche=os.getenv("DEFAULT_NICHE", "entertainment"),
                target_audience=os.getenv("TARGET_AUDIENCE", "gen-z"),
                content_language=os.getenv("CONTENT_LANGUAGE", "en"),
            ),
            scrape_interval_minutes=int(os.getenv("SCRAPE_INTERVAL_MINUTES", "60")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            log_file=os.getenv("LOG_FILE", "logs/app.log"),
        )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings.from_env()


# Quality presets
QUALITY_PRESETS = {
    "720p": {
        "resolution": (720, 1280),
        "bitrate": "5M",
        "fps": 30
    },
    "1080p": {
        "resolution": (1080, 1920),
        "bitrate": "8M",
        "fps": 30
    },
    "4k": {
        "resolution": (2160, 3840),
        "bitrate": "20M",
        "fps": 60
    }
}


# Platform-specific settings
PLATFORM_SPECS = {
    "tiktok": {
        "max_duration": 180,  # 3 minutes
        "min_duration": 5,
        "max_file_size_mb": 287,
        "aspect_ratio": "9:16",
        "resolution": (1080, 1920),
        "formats": ["mp4", "mov"],
        "max_caption_length": 2200,
        "max_hashtags": 100
    },
    "instagram_reels": {
        "max_duration": 90,
        "min_duration": 3,
        "max_file_size_mb": 250,
        "aspect_ratio": "9:16",
        "resolution": (1080, 1920),
        "formats": ["mp4", "mov"],
        "max_caption_length": 2200,
        "max_hashtags": 30
    },
    "youtube_shorts": {
        "max_duration": 60,
        "min_duration": 15,
        "max_file_size_mb": 256,
        "aspect_ratio": "9:16",
        "resolution": (1080, 1920),
        "formats": ["mp4", "mov", "webm"],
        "max_caption_length": 100,
        "max_hashtags": 15
    }
}