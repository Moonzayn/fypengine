"""
Competitor Scraper
Scrapes competitor profiles, videos, and performance metrics
"""

import asyncio
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base_scraper import BaseScraper, ScraperConfig, ScrapedItem
from .tiktok_api import TikTokAPI
from config.settings import get_settings
from config.constants import PLATFORM_URLS
from utils.logger import get_logger
from utils.helpers import (
    generate_id,
    timestamp_iso,
    parse_formatted_number,
    format_number,
    calculate_engagement_rate,
    time_ago
)

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class CompetitorProfile(ScrapedItem):
    """Competitor profile data structure"""
    username: str = ""
    display_name: str = ""
    bio: str = ""
    profile_url: str = ""
    avatar_url: str = ""
    follower_count: int = 0
    following_count: int = 0
    like_count: int = 0
    video_count: int = 0
    verified: bool = False
    avg_views: int = 0
    avg_likes: int = 0
    avg_comments: int = 0
    avg_shares: int = 0
    engagement_rate: float = 0.0
    posting_frequency: str = ""
    best_posting_time: str = ""
    top_hashtags: List[str] = field(default_factory=list)
    top_sounds: List[str] = field(default_factory=list)
    content_themes: List[str] = field(default_factory=list)
    recent_videos: List[Dict] = field(default_factory=list)
    growth_rate: str = ""
    niche: str = ""


@dataclass
class CompetitorVideo(ScrapedItem):
    """Competitor video data structure"""
    video_id: str = ""
    author: str = ""
    description: str = ""
    video_url: str = ""
    thumbnail_url: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    duration: int = 0
    posted_at: str = ""
    hashtags: List[str] = field(default_factory=list)
    sound_name: str = ""
    engagement_rate: float = 0.0
    performance_score: float = 0.0


class CompetitorScraper(BaseScraper):
    """
    Scraper for competitor analysis
    Collects competitor profiles, videos, and performance metrics
    """
    
    USER_URL = PLATFORM_URLS["tiktok"]["user"]
    
    # Default competitors to track (can be configured)
    DEFAULT_COMPETITORS = [
        "charlidamelio",
        "khaby.lame",
        "bellapoarch",
        "addisonre",
        "zachking"
    ]
    
    def __init__(
        self,
        config: Optional[ScraperConfig] = None,
        competitors: Optional[List[str]] = None
    ):
        super().__init__(config or ScraperConfig(max_items=10))
        self.api = TikTokAPI()
        self.competitors = competitors or self.DEFAULT_COMPETITORS
        self.profiles: List[CompetitorProfile] = []
    
    def get_output_path(self) -> Path:
        return settings.paths.competitors_file
    
    def set_competitors(self, usernames: List[str]):
        """Set list of competitors to track"""
        self.competitors = [u.lstrip("@") for u in usernames]
        logger.info(f"Tracking {len(self.competitors)} competitors")
    
    def add_competitor(self, username: str):
        """Add a competitor to track"""
        username = username.lstrip("@")
        if username not in self.competitors:
            self.competitors.append(username)
            logger.info(f"Added competitor: @{username}")
    
    def remove_competitor(self, username: str):
        """Remove a competitor from tracking"""
        username = username.lstrip("@")
        if username in self.competitors:
            self.competitors.remove(username)
            logger.info(f"Removed competitor: @{username}")
    
    async def scrape(self) -> List[Dict]:
        """Main scraping method for competitors"""
        logger.info(f"Starting competitor scrape for {len(self.competitors)} accounts...")
        
        all_competitors = []
        
        try:
            for username in self.competitors[:self.config.max_items]:
                try:
                    logger.info(f"Scraping @{username}...")
                    
                    # Get profile data
                    profile_data = await self._scrape_profile(username)
                    
                    if profile_data:
                        # Get recent videos
                        videos = await self._scrape_recent_videos(username)
                        profile_data["recent_videos"] = videos
                        
                        # Calculate metrics
                        profile_data = self._calculate_metrics(profile_data, videos)
                        
                        # Analyze content
                        profile_data = self._analyze_content(profile_data, videos)
                        
                        all_competitors.append(profile_data)
                        logger.success(f"Scraped @{username} - {format_number(profile_data.get('follower_count', 0))} followers")
                    
                    await self.random_delay(1.5)
                    
                except Exception as e:
                    self.log_error(e, f"scrape_competitor_{username}")
            
            # Sort by follower count
            all_competitors = sorted(
                all_competitors,
                key=lambda x: x.get("follower_count", 0),
                reverse=True
            )
            
            self.scraped_data = all_competitors
            logger.success(f"Scraped {len(all_competitors)} competitors")
            
        except Exception as e:
            self.log_error(e, "competitor_scrape")
        
        return all_competitors
    
    async def _scrape_profile(self, username: str) -> Optional[Dict]:
        """Scrape a competitor's profile"""
        try:
            url = f"https://www.tiktok.com/@{username}"
            
            await self.page.goto(url, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Check if profile exists
            not_found = await self.page.query_selector('[class*="NotFound"], [class*="ErrorPage"]')
            if not_found:
                logger.warning(f"Profile not found: @{username}")
                return None
            
            # Extract display name
            display_name = await self.safe_get_text(
                '[data-e2e="user-title"], [class*="ShareTitle"], h1'
            )
            
            # Extract bio
            bio = await self.safe_get_text(
                '[data-e2e="user-bio"], [class*="ShareDesc"], [class*="UserBio"]'
            )
            
            # Extract avatar
            avatar_url = await self.safe_get_attribute(
                '[data-e2e="user-avatar"] img, [class*="Avatar"] img',
                'src'
            )
            
            # Extract follower count
            follower_text = await self.safe_get_text(
                '[data-e2e="followers-count"], [class*="FollowerCount"]'
            )
            follower_count = parse_formatted_number(follower_text)
            
            # Extract following count
            following_text = await self.safe_get_text(
                '[data-e2e="following-count"], [class*="FollowingCount"]'
            )
            following_count = parse_formatted_number(following_text)
            
            # Extract like count
            like_text = await self.safe_get_text(
                '[data-e2e="likes-count"], [class*="LikeCount"]'
            )
            like_count = parse_formatted_number(like_text)
            
            # Check if verified
            verified = await self.page.query_selector(
                '[data-e2e="verified-badge"], [class*="VerifyBadge"]'
            ) is not None
            
            # Count videos (approximate)
            video_elements = await self.get_all_elements(
                '[data-e2e="user-post-item"], [class*="DivItemCard"]'
            )
            video_count = len(video_elements)
            
            profile = CompetitorProfile(
                id=generate_id("comp"),
                username=username,
                display_name=display_name,
                bio=bio,
                profile_url=url,
                avatar_url=avatar_url,
                follower_count=follower_count,
                following_count=following_count,
                like_count=like_count,
                video_count=video_count,
                verified=verified
            )
            
            return profile.to_dict()
            
        except Exception as e:
            self.log_error(e, f"scrape_profile_{username}")
            return None
    
    async def _scrape_recent_videos(
        self,
        username: str,
        limit: int = 12
    ) -> List[Dict]:
        """Scrape recent videos from a competitor's profile"""
        videos = []
        
        try:
            # Scroll to load more videos
            await self.scroll_page(scrolls=3, delay=1.0)
            
            # Find video elements
            video_elements = await self.get_all_elements(
                '[data-e2e="user-post-item"], '
                '[class*="DivItemCard"], '
                '[class*="VideoCard"]'
            )
            
            for element in video_elements[:limit]:
                try:
                    video_data = await self._extract_video_from_profile(element, username)
                    if video_data:
                        videos.append(video_data)
                except Exception as e:
                    logger.debug(f"Error extracting video: {e}")
            
            logger.debug(f"Found {len(videos)} videos for @{username}")
            
        except Exception as e:
            self.log_error(e, f"scrape_videos_{username}")
        
        return videos
    
    async def _extract_video_from_profile(
        self,
        element,
        username: str
    ) -> Optional[Dict]:
        """Extract video data from profile video element"""
        try:
            # Get video link
            link = await element.query_selector('a[href*="/video/"]')
            if not link:
                return None
            
            video_url = await link.get_attribute("href")
            video_id = self._extract_video_id(video_url)
            
            # Get views
            views_el = await element.query_selector(
                '[data-e2e="video-views"], [class*="VideoCount"], [class*="PlayCount"]'
            )
            views = 0
            if views_el:
                views_text = await views_el.text_content()
                views = parse_formatted_number(views_text or "0")
            
            # Get thumbnail
            thumb_el = await element.query_selector('img')
            thumbnail = ""
            if thumb_el:
                thumbnail = await thumb_el.get_attribute("src") or ""
            
            # Get description (may need to click/hover)
            description = await self.safe_get_text('[class*="Caption"], [class*="Desc"]')
            
            # Extract hashtags from description
            hashtags = [f"#{tag}" for tag in re.findall(r'#(\w+)', description)]
            
            video = CompetitorVideo(
                id=generate_id("vid"),
                video_id=video_id,
                author=username,
                description=description,
                video_url=video_url or "",
                thumbnail_url=thumbnail,
                views=views,
                hashtags=hashtags
            )
            
            return video.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting video: {e}")
            return None
    
    async def scrape_video_details(self, video_url: str) -> Optional[Dict]:
        """Scrape detailed information about a specific video"""
        try:
            await self.page.goto(video_url, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Extract video ID
            video_id = self._extract_video_id(video_url)
            
            # Get author
            author = await self.safe_get_text(
                '[data-e2e="video-author-uniqueid"], [class*="AuthorTitle"]'
            )
            author = author.lstrip("@")
            
            # Get description
            description = await self.safe_get_text(
                '[data-e2e="video-desc"], [class*="VideoDesc"]'
            )
            
            # Get views
            views_text = await self.safe_get_text(
                '[data-e2e="video-views"], [class*="ViewCount"]'
            )
            views = parse_formatted_number(views_text)
            
            # Get likes
            likes_text = await self.safe_get_text(
                '[data-e2e="like-count"], [data-e2e="browse-like-count"]'
            )
            likes = parse_formatted_number(likes_text)
            
            # Get comments
            comments_text = await self.safe_get_text(
                '[data-e2e="comment-count"], [data-e2e="browse-comment-count"]'
            )
            comments = parse_formatted_number(comments_text)
            
            # Get shares
            shares_text = await self.safe_get_text(
                '[data-e2e="share-count"]'
            )
            shares = parse_formatted_number(shares_text)
            
            # Get saves/bookmarks
            saves_text = await self.safe_get_text(
                '[data-e2e="undefined-count"], [class*="BookmarkCount"]'
            )
            saves = parse_formatted_number(saves_text)
            
            # Get sound
            sound_name = await self.safe_get_text(
                '[data-e2e="video-music"], [class*="MusicTitle"]'
            )
            
            # Get posted time
            posted_at = await self.safe_get_text(
                '[data-e2e="video-timestamp"], [class*="CreateTime"]'
            )
            
            # Extract hashtags
            hashtags = [f"#{tag}" for tag in re.findall(r'#(\w+)', description)]
            
            # Calculate engagement rate
            engagement_rate = calculate_engagement_rate(
                likes, comments, shares, views, saves
            )
            
            video = CompetitorVideo(
                id=generate_id("vid"),
                video_id=video_id,
                author=author,
                description=description,
                video_url=video_url,
                views=views,
                likes=likes,
                comments=comments,
                shares=shares,
                saves=saves,
                hashtags=hashtags,
                sound_name=sound_name,
                posted_at=posted_at,
                engagement_rate=engagement_rate
            )
            
            return video.to_dict()
            
        except Exception as e:
            self.log_error(e, f"scrape_video_{video_url}")
            return None
    
    def _extract_video_id(self, url: str) -> str:
        """Extract video ID from URL"""
        if not url:
            return ""
        
        match = re.search(r'/video/(\d+)', url)
        return match.group(1) if match else ""
    
    def _calculate_metrics(
        self,
        profile: Dict,
        videos: List[Dict]
    ) -> Dict:
        """Calculate performance metrics for competitor"""
        if not videos:
            return profile
        
        # Calculate averages
        total_views = sum(v.get("views", 0) for v in videos)
        total_likes = sum(v.get("likes", 0) for v in videos)
        total_comments = sum(v.get("comments", 0) for v in videos)
        total_shares = sum(v.get("shares", 0) for v in videos)
        
        video_count = len(videos)
        
        profile["avg_views"] = total_views // video_count if video_count else 0
        profile["avg_likes"] = total_likes // video_count if video_count else 0
        profile["avg_comments"] = total_comments // video_count if video_count else 0
        profile["avg_shares"] = total_shares // video_count if video_count else 0
        
        # Calculate engagement rate
        if profile["avg_views"] > 0:
            profile["engagement_rate"] = calculate_engagement_rate(
                profile["avg_likes"],
                profile["avg_comments"],
                profile["avg_shares"],
                profile["avg_views"]
            )
        
        # Estimate posting frequency
        profile["posting_frequency"] = self._estimate_posting_frequency(videos)
        
        # Determine growth rate category
        follower_count = profile.get("follower_count", 0)
        if follower_count > 10_000_000:
            profile["growth_rate"] = "mega_influencer"
        elif follower_count > 1_000_000:
            profile["growth_rate"] = "macro_influencer"
        elif follower_count > 100_000:
            profile["growth_rate"] = "mid_tier_influencer"
        elif follower_count > 10_000:
            profile["growth_rate"] = "micro_influencer"
        else:
            profile["growth_rate"] = "nano_influencer"
        
        return profile
    
    def _analyze_content(
        self,
        profile: Dict,
        videos: List[Dict]
    ) -> Dict:
        """Analyze content patterns from videos"""
        if not videos:
            return profile
        
        # Extract all hashtags
        all_hashtags = []
        for video in videos:
            all_hashtags.extend(video.get("hashtags", []))
        
        # Count hashtag frequency
        hashtag_counts = {}
        for tag in all_hashtags:
            tag_lower = tag.lower()
            hashtag_counts[tag_lower] = hashtag_counts.get(tag_lower, 0) + 1
        
        # Get top hashtags
        sorted_hashtags = sorted(
            hashtag_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        profile["top_hashtags"] = [tag for tag, _ in sorted_hashtags[:10]]
        
        # Extract sounds
        sounds = [v.get("sound_name", "") for v in videos if v.get("sound_name")]
        sound_counts = {}
        for sound in sounds:
            sound_counts[sound] = sound_counts.get(sound, 0) + 1
        
        sorted_sounds = sorted(
            sound_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )
        profile["top_sounds"] = [sound for sound, _ in sorted_sounds[:5]]
        
        # Analyze content themes from descriptions
        profile["content_themes"] = self._extract_content_themes(videos)
        
        return profile
    
    def _estimate_posting_frequency(self, videos: List[Dict]) -> str:
        """Estimate posting frequency based on video timestamps"""
        if len(videos) < 2:
            return "unknown"
        
        # This is a simplified estimation
        # In production, you'd parse actual timestamps
        video_count = len(videos)
        
        if video_count >= 10:
            return "daily"
        elif video_count >= 5:
            return "several_times_weekly"
        elif video_count >= 2:
            return "weekly"
        else:
            return "occasional"
    
    def _extract_content_themes(self, videos: List[Dict]) -> List[str]:
        """Extract content themes from video descriptions"""
        themes = set()
        
        # Keywords to theme mapping
        theme_keywords = {
            "tutorial": ["how to", "tutorial", "learn", "step by step", "tips"],
            "comedy": ["funny", "comedy", "lol", "😂", "joke", "humor"],
            "dance": ["dance", "dancing", "choreography", "moves"],
            "challenge": ["challenge", "try", "trend"],
            "lifestyle": ["day in", "routine", "vlog", "life"],
            "beauty": ["makeup", "skincare", "beauty", "grwm"],
            "food": ["recipe", "cooking", "food", "eat"],
            "fitness": ["workout", "fitness", "gym", "exercise"],
            "education": ["learn", "fact", "did you know", "education"],
            "reaction": ["reaction", "reacting", "duet", "stitch"]
        }
        
        for video in videos:
            description = video.get("description", "").lower()
            
            for theme, keywords in theme_keywords.items():
                if any(keyword in description for keyword in keywords):
                    themes.add(theme)
        
        return list(themes)
    
    async def compare_competitors(self) -> Dict:
        """Generate comparison report for all tracked competitors"""
        if not self.scraped_data:
            await self.scrape()
        
        comparison = {
            "generated_at": timestamp_iso(),
            "competitor_count": len(self.scraped_data),
            "competitors": [],
            "insights": {}
        }
        
        for comp in self.scraped_data:
            comparison["competitors"].append({
                "username": comp.get("username"),
                "followers": comp.get("follower_count", 0),
                "avg_views": comp.get("avg_views", 0),
                "engagement_rate": comp.get("engagement_rate", 0),
                "posting_frequency": comp.get("posting_frequency", "unknown"),
                "top_hashtags": comp.get("top_hashtags", [])[:5]
            })
        
        # Generate insights
        if self.scraped_data:
            # Find best engagement rate
            best_engagement = max(
                self.scraped_data,
                key=lambda x: x.get("engagement_rate", 0)
            )
            comparison["insights"]["best_engagement"] = {
                "username": best_engagement.get("username"),
                "rate": best_engagement.get("engagement_rate", 0)
            }
            
            # Find most common hashtags
            all_hashtags = []
            for comp in self.scraped_data:
                all_hashtags.extend(comp.get("top_hashtags", []))
            
            hashtag_counts = {}
            for tag in all_hashtags:
                hashtag_counts[tag] = hashtag_counts.get(tag, 0) + 1
            
            common_hashtags = sorted(
                hashtag_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:10]
            
            comparison["insights"]["common_hashtags"] = [
                {"tag": tag, "used_by": count}
                for tag, count in common_hashtags
            ]
            
            # Average metrics
            avg_followers = sum(
                c.get("follower_count", 0) for c in self.scraped_data
            ) // len(self.scraped_data)
            avg_engagement = sum(
                c.get("engagement_rate", 0) for c in self.scraped_data
            ) / len(self.scraped_data)
            
            comparison["insights"]["averages"] = {
                "followers": avg_followers,
                "engagement_rate": round(avg_engagement, 2)
            }
        
        return comparison
    
    async def find_similar_creators(
        self,
        username: str,
        limit: int = 5
    ) -> List[Dict]:
        """Find creators similar to the given username"""
        similar = []
        
        try:
            # Get profile of target user
            target_profile = await self._scrape_profile(username)
            
            if not target_profile:
                return similar
            
            # Get their videos
            target_videos = await self._scrape_recent_videos(username)
            
            # Extract characteristics
            target_hashtags = set()
            for video in target_videos:
                target_hashtags.update(video.get("hashtags", []))
            
            # Search for users with similar hashtags
            for hashtag in list(target_hashtags)[:3]:
                try:
                    tag = hashtag.lstrip("#")
                    url = f"https://www.tiktok.com/tag/{tag}"
                    
                    await self.page.goto(url, wait_until="networkidle")
                    await self.random_delay()
                    
                    # Find creator links
                    creator_links = await self.get_all_elements(
                        'a[href*="/@"]'
                    )
                    
                    for link in creator_links[:10]:
                        href = await link.get_attribute("href")
                        if href:
                            match = re.search(r'/@(\w+)', href)
                            if match:
                                found_username = match.group(1)
                                if found_username != username:
                                    similar.append({
                                        "username": found_username,
                                        "found_via": hashtag
                                    })
                    
                except Exception as e:
                    logger.debug(f"Error finding similar for {hashtag}: {e}")
            
            # Deduplicate
            seen = set()
            unique_similar = []
            for item in similar:
                if item["username"] not in seen:
                    seen.add(item["username"])
                    unique_similar.append(item)
            
            return unique_similar[:limit]
            
        except Exception as e:
            self.log_error(e, f"find_similar_{username}")
            return similar