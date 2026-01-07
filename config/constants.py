"""
Application Constants and Static Values
"""

from enum import Enum
from typing import Dict, List

# ═══════════════════════════════════════════════════════════════
# PLATFORM CONSTANTS
# ═══════════════════════════════════════════════════════════════

SUPPORTED_PLATFORMS = ["tiktok", "instagram", "youtube"]

PLATFORM_URLS = {
    "tiktok": {
        "base": "https://www.tiktok.com",
        "trending": "https://www.tiktok.com/discover",
        "search": "https://www.tiktok.com/search",
        "user": "https://www.tiktok.com/@{username}",
        "video": "https://www.tiktok.com/@{username}/video/{video_id}",
        "hashtag": "https://www.tiktok.com/tag/{hashtag}",
        "sound": "https://www.tiktok.com/music/{sound_id}",
    },
    "instagram": {
        "base": "https://www.instagram.com",
        "reels": "https://www.instagram.com/reels/",
        "user": "https://www.instagram.com/{username}",
    },
    "youtube": {
        "base": "https://www.youtube.com",
        "shorts": "https://www.youtube.com/shorts/",
    }
}

# ═══════════════════════════════════════════════════════════════
# VIDEO CONSTANTS
# ═══════════════════════════════════════════════════════════════

VIDEO_FORMATS = {
    "mp4": {
        "extension": ".mp4",
        "codec": "libx264",
        "audio_codec": "aac",
        "mime_type": "video/mp4"
    },
    "mov": {
        "extension": ".mov",
        "codec": "libx264",
        "audio_codec": "aac",
        "mime_type": "video/quicktime"
    },
    "webm": {
        "extension": ".webm",
        "codec": "libvpx-vp9",
        "audio_codec": "libopus",
        "mime_type": "video/webm"
    }
}

ASPECT_RATIOS = {
    "vertical": {
        "ratio": "9:16",
        "width": 1080,
        "height": 1920,
        "platforms": ["tiktok", "instagram_reels", "youtube_shorts"]
    },
    "square": {
        "ratio": "1:1",
        "width": 1080,
        "height": 1080,
        "platforms": ["instagram_feed"]
    },
    "horizontal": {
        "ratio": "16:9",
        "width": 1920,
        "height": 1080,
        "platforms": ["youtube"]
    }
}

QUALITY_SETTINGS = {
    "low": {
        "resolution": (540, 960),
        "bitrate": "2M",
        "fps": 24
    },
    "medium": {
        "resolution": (720, 1280),
        "bitrate": "5M",
        "fps": 30
    },
    "high": {
        "resolution": (1080, 1920),
        "bitrate": "8M",
        "fps": 30
    },
    "ultra": {
        "resolution": (1080, 1920),
        "bitrate": "12M",
        "fps": 60
    }
}

# ═══════════════════════════════════════════════════════════════
# NICHE DEFINITIONS
# ═══════════════════════════════════════════════════════════════

NICHES = {
    "entertainment": {
        "name": "Entertainment",
        "keywords": ["funny", "comedy", "viral", "trending", "challenge"],
        "hashtags": ["#fyp", "#viral", "#funny", "#comedy", "#entertainment"],
        "audience": "gen-z, millennials"
    },
    "education": {
        "name": "Education",
        "keywords": ["learn", "tips", "how to", "tutorial", "facts"],
        "hashtags": ["#LearnOnTikTok", "#edutok", "#tips", "#howto", "#facts"],
        "audience": "students, professionals"
    },
    "fitness": {
        "name": "Fitness & Health",
        "keywords": ["workout", "fitness", "gym", "health", "exercise"],
        "hashtags": ["#FitTok", "#workout", "#fitness", "#gym", "#health"],
        "audience": "fitness enthusiasts"
    },
    "beauty": {
        "name": "Beauty & Fashion",
        "keywords": ["makeup", "skincare", "fashion", "style", "beauty"],
        "hashtags": ["#BeautyTok", "#makeup", "#skincare", "#fashion", "#grwm"],
        "audience": "beauty enthusiasts"
    },
    "food": {
        "name": "Food & Cooking",
        "keywords": ["recipe", "cooking", "food", "foodie", "eat"],
        "hashtags": ["#FoodTok", "#recipe", "#cooking", "#foodie", "#yummy"],
        "audience": "food lovers"
    },
    "tech": {
        "name": "Technology",
        "keywords": ["tech", "gadgets", "apps", "coding", "ai"],
        "hashtags": ["#TechTok", "#tech", "#gadgets", "#coding", "#ai"],
        "audience": "tech enthusiasts"
    },
    "business": {
        "name": "Business & Finance",
        "keywords": ["money", "business", "investing", "entrepreneur", "finance"],
        "hashtags": ["#BusinessTok", "#moneytok", "#investing", "#entrepreneur"],
        "audience": "entrepreneurs, professionals"
    },
    "lifestyle": {
        "name": "Lifestyle",
        "keywords": ["life", "daily", "routine", "vlog", "day in life"],
        "hashtags": ["#lifestyle", "#dayinmylife", "#routine", "#vlog"],
        "audience": "general audience"
    },
    "gaming": {
        "name": "Gaming",
        "keywords": ["gaming", "game", "gamer", "gameplay", "esports"],
        "hashtags": ["#GamingTikTok", "#gamer", "#gaming", "#gameplay"],
        "audience": "gamers"
    },
    "music": {
        "name": "Music",
        "keywords": ["music", "song", "singing", "cover", "musician"],
        "hashtags": ["#MusicTikTok", "#singer", "#music", "#cover", "#song"],
        "audience": "music lovers"
    }
}

# ═══════════════════════════════════════════════════════════════
# VIRALITY & ENGAGEMENT METRICS
# ═══════════════════════════════════════════════════════════════

ENGAGEMENT_WEIGHTS = {
    "views": 1.0,
    "likes": 2.0,
    "comments": 3.0,
    "shares": 4.0,
    "saves": 5.0,
    "watch_time": 3.5,
    "completion_rate": 4.0
}

VIRALITY_THRESHOLDS = {
    "low": {
        "min_score": 0,
        "max_score": 30,
        "label": "Low Viral Potential",
        "color": "#ff4444"
    },
    "medium": {
        "min_score": 30,
        "max_score": 60,
        "label": "Medium Viral Potential",
        "color": "#ffaa00"
    },
    "high": {
        "min_score": 60,
        "max_score": 85,
        "label": "High Viral Potential",
        "color": "#00cc66"
    },
    "viral": {
        "min_score": 85,
        "max_score": 100,
        "label": "Viral Potential",
        "color": "#00ff88"
    }
}

ENGAGEMENT_RATE_BENCHMARKS = {
    "excellent": 10.0,  # 10%+ engagement rate
    "good": 6.0,        # 6-10%
    "average": 3.0,     # 3-6%
    "below_average": 1.0,  # 1-3%
    "poor": 0           # <1%
}

# ═══════════════════════════════════════════════════════════════
# TIMING CONSTANTS
# ═══════════════════════════════════════════════════════════════

OPTIMAL_POSTING_TIMES = {
    "weekday": {
        "morning": {"start": "06:00", "end": "09:00", "score": 70},
        "lunch": {"start": "12:00", "end": "14:00", "score": 85},
        "evening": {"start": "19:00", "end": "22:00", "score": 95},
        "night": {"start": "22:00", "end": "00:00", "score": 75}
    },
    "weekend": {
        "morning": {"start": "09:00", "end": "12:00", "score": 80},
        "afternoon": {"start": "14:00", "end": "17:00", "score": 90},
        "evening": {"start": "19:00", "end": "23:00", "score": 95}
    }
}

TIMEZONE_ADJUSTMENTS = {
    "US_EAST": -5,
    "US_WEST": -8,
    "UK": 0,
    "EU_CENTRAL": 1,
    "ASIA_SINGAPORE": 8,
    "ASIA_TOKYO": 9,
    "AUSTRALIA": 10
}

# ═══════════════════════════════════════════════════════════════
# CONTENT CONSTANTS
# ═══════════════════════════════════════════════════════════════

HOOK_TYPES = [
    "question",
    "controversy",
    "curiosity_gap",
    "shock_value",
    "social_proof",
    "fomo",
    "story",
    "challenge",
    "secret",
    "direct_address"
]

CONTENT_STYLES = [
    "educational",
    "entertaining",
    "inspirational",
    "controversial",
    "tutorial",
    "storytelling",
    "reaction",
    "challenge",
    "behind_the_scenes",
    "day_in_life"
]

EMOTIONAL_TRIGGERS = [
    "curiosity",
    "surprise",
    "humor",
    "inspiration",
    "nostalgia",
    "fear_of_missing_out",
    "controversy",
    "satisfaction",
    "relatability",
    "shock"
]

CTA_TYPES = [
    "follow_for_more",
    "comment_below",
    "share_with_friend",
    "save_for_later",
    "check_link_bio",
    "duet_this",
    "try_this",
    "tag_someone"
]

# ═══════════════════════════════════════════════════════════════
# SUBTITLE CONSTANTS
# ═══════════════════════════════════════════════════════════════

SUBTITLE_STYLES = {
    "default": {
        "font": "Arial",
        "size": 24,
        "color": "white",
        "bg_color": "black@0.7",
        "position": "bottom",
        "max_chars_per_line": 35
    },
    "tiktok": {
        "font": "Proxima Nova Bold",
        "size": 28,
        "color": "white",
        "bg_color": "none",
        "stroke_color": "black",
        "stroke_width": 2,
        "position": "center",
        "max_chars_per_line": 30
    },
    "minimal": {
        "font": "Helvetica",
        "size": 22,
        "color": "white",
        "bg_color": "none",
        "position": "bottom",
        "max_chars_per_line": 40
    },
    "bold": {
        "font": "Impact",
        "size": 32,
        "color": "yellow",
        "bg_color": "black@0.8",
        "position": "center",
        "max_chars_per_line": 25
    }
}

# ═══════════════════════════════════════════════════════════════
# API RATE LIMITS
# ═══════════════════════════════════════════════════════════════

RATE_LIMITS = {
    "scraping": {
        "requests_per_minute": 30,
        "delay_between_requests": 2.0,
        "max_concurrent": 5
    },
    "ai_generation": {
        "requests_per_minute": 60,
        "tokens_per_minute": 90000
    },
    "posting": {
        "posts_per_day_tiktok": 10,
        "posts_per_day_instagram": 25,
        "posts_per_day_youtube": 50,
        "min_interval_minutes": 30
    }
}

# ═══════════════════════════════════════════════════════════════
# ERROR MESSAGES
# ═══════════════════════════════════════════════════════════════

ERROR_MESSAGES = {
    "scraping_failed": "Failed to scrape data. Please try again later.",
    "api_key_missing": "API key not configured. Please check your .env file.",
    "file_not_found": "Required file not found: {filename}",
    "invalid_format": "Invalid format. Expected: {expected}",
    "rate_limited": "Rate limit exceeded. Please wait {wait_time} seconds.",
    "upload_failed": "Failed to upload to {platform}. Error: {error}",
    "processing_failed": "Video processing failed: {error}"
}

# ═══════════════════════════════════════════════════════════════
# SUCCESS MESSAGES
# ═══════════════════════════════════════════════════════════════

SUCCESS_MESSAGES = {
    "scraping_complete": "Successfully scraped {count} items",
    "generation_complete": "Generated {count} {item_type}",
    "upload_complete": "Successfully uploaded to {platform}",
    "processing_complete": "Video processed and saved to {path}"
}

# ═══════════════════════════════════════════════════════════════
# BROWSER CONFIGURATION
# ═══════════════════════════════════════════════════════════════

BROWSER_CONFIG = {
    "user_agents": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ],
    "viewport": {
        "width": 1920,
        "height": 1080
    },
    "headless": True,
    "timeout": 30000
}

# ═══════════════════════════════════════════════════════════════
# FYP OPTIMIZATION FACTORS
# ═══════════════════════════════════════════════════════════════

FYP_FACTORS = {
    "watch_time": {
        "weight": 0.35,
        "description": "Percentage of video watched"
    },
    "completion_rate": {
        "weight": 0.25,
        "description": "Users who watched to the end"
    },
    "engagement": {
        "weight": 0.20,
        "description": "Likes, comments, shares, saves"
    },
    "shares": {
        "weight": 0.10,
        "description": "Number of shares (high value action)"
    },
    "profile_visits": {
        "weight": 0.05,
        "description": "Users who visited profile after watching"
    },
    "follows": {
        "weight": 0.05,
        "description": "New followers from video"
    }
}

# Hashtag categories by size
HASHTAG_SIZE_CATEGORIES = {
    "mega": {"min_views": 1_000_000_000, "max_count": 1},
    "large": {"min_views": 100_000_000, "max_count": 1},
    "medium": {"min_views": 10_000_000, "max_count": 2},
    "small": {"min_views": 1_000_000, "max_count": 1},
    "micro": {"min_views": 0, "max_count": 1}
}