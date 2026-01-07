"""
Trending Content Scraper
Scrapes trending videos, topics, and content from TikTok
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
    calculate_engagement_rate,
    calculate_virality_score
)

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class TrendingVideo(ScrapedItem):
    """Trending video data structure"""
    video_id: str = ""
    author: str = ""
    author_id: str = ""
    description: str = ""
    hashtags: List[str] = field(default_factory=list)
    sound_name: str = ""
    sound_id: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    saves: int = 0
    duration: int = 0
    posted_at: str = ""
    video_url: str = ""
    thumbnail_url: str = ""
    engagement_rate: float = 0.0
    virality_score: float = 0.0
    
    def __post_init__(self):
        if self.views > 0:
            self.engagement_rate = calculate_engagement_rate(
                self.likes, self.comments, self.shares, self.views, self.saves
            )
            self.virality_score = calculate_virality_score(
                self.views, self.likes, self.comments, self.shares, self.saves
            )


@dataclass
class TrendingTopic(ScrapedItem):
    """Trending topic data structure"""
    name: str = ""
    description: str = ""
    video_count: int = 0
    view_count: int = 0
    trend_score: float = 0.0
    category: str = ""


class TrendingScraper(BaseScraper):
    """
    Scraper for TikTok trending content
    Collects trending videos, topics, and viral content
    """
    
    DISCOVER_URL = PLATFORM_URLS["tiktok"]["trending"]
    FYP_URL = PLATFORM_URLS["tiktok"]["base"]
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        super().__init__(config or ScraperConfig(max_items=50))
        self.api = TikTokAPI()
        self.trending_videos: List[TrendingVideo] = []
        self.trending_topics: List[TrendingTopic] = []
    
    def get_output_path(self) -> Path:
        return settings.paths.trending_file
    
    async def scrape(self) -> List[Dict]:
        """Main scraping method for trending content"""
        logger.info("Starting trending content scrape...")
        
        all_data = []
        
        try:
            # Method 1: Scrape discover page
            discover_data = await self._scrape_discover_page()
            all_data.extend(discover_data)
            
            # Method 2: Scrape FYP videos
            fyp_data = await self._scrape_fyp()
            all_data.extend(fyp_data)
            
            # Method 3: Use API if available
            api_data = await self._scrape_via_api()
            all_data.extend(api_data)
            
            # Deduplicate and sort by virality
            all_data = self._deduplicate_videos(all_data)
            all_data = sorted(all_data, key=lambda x: x.get("virality_score", 0), reverse=True)
            
            # Limit to max items
            all_data = all_data[:self.config.max_items]
            
            self.scraped_data = all_data
            logger.success(f"Scraped {len(all_data)} trending items")
            
        except Exception as e:
            self.log_error(e, "trending_scrape")
        
        return all_data
    
    async def _scrape_discover_page(self) -> List[Dict]:
        """Scrape TikTok discover page for trending content"""
        logger.info("Scraping discover page...")
        videos = []
        
        try:
            await self.page.goto(self.DISCOVER_URL, wait_until="networkidle")
            await self.random_delay()
            
            # Handle popups
            await self.handle_popups()
            
            # Scroll to load more content
            await self.scroll_page(scrolls=5, delay=1.5)
            
            # Extract trending sections
            sections = await self.get_all_elements('[class*="DivDiscoverContainer"] > div')
            
            for section in sections:
                try:
                    # Get section title (trend category)
                    title_el = await section.query_selector('h2, [class*="Title"]')
                    section_title = await title_el.text_content() if title_el else "General"
                    
                    # Get video cards in section
                    video_cards = await section.query_selector_all('[class*="DivItemCard"], [class*="VideoCard"]')
                    
                    for card in video_cards[:10]:  # Limit per section
                        video_data = await self._extract_video_from_card(card, section_title)
                        if video_data:
                            videos.append(video_data)
                    
                except Exception as e:
                    logger.debug(f"Error processing section: {e}")
                    continue
            
            logger.info(f"Found {len(videos)} videos from discover page")
            
        except Exception as e:
            self.log_error(e, "discover_page")
        
        return videos
    
    async def _scrape_fyp(self) -> List[Dict]:
        """Scrape For You Page for trending videos"""
        logger.info("Scraping For You Page...")
        videos = []
        
        try:
            await self.page.goto(self.FYP_URL, wait_until="networkidle")
            await self.random_delay(1.5)
            
            # Handle login/popup modals
            await self.handle_popups()
            
            # Scroll through FYP
            await self.scroll_page(scrolls=8, delay=2.0)
            
            # Extract video elements
            video_elements = await self.get_all_elements(
                '[class*="DivItemContainerV2"], '
                '[class*="video-feed-item"], '
                '[data-e2e="recommend-list-item-container"]'
            )
            
            for element in video_elements[:self.config.max_items]:
                try:
                    video_data = await self._extract_video_data(element)
                    if video_data:
                        videos.append(video_data)
                except Exception as e:
                    logger.debug(f"Error extracting video: {e}")
                    continue
            
            logger.info(f"Found {len(videos)} videos from FYP")
            
        except Exception as e:
            self.log_error(e, "fyp_scrape")
        
        return videos
    
    async def _scrape_via_api(self) -> List[Dict]:
        """Scrape trending videos via API"""
        logger.info("Fetching trending via API...")
        videos = []
        
        try:
            await self.api.initialize(self.page)
            
            # Get trending videos
            api_videos = await self.api.get_trending_videos(count=30)
            
            for item in api_videos:
                try:
                    video = self._parse_api_video(item)
                    if video:
                        videos.append(video)
                except Exception as e:
                    logger.debug(f"Error parsing API video: {e}")
            
            logger.info(f"Got {len(videos)} videos from API")
            
        except Exception as e:
            self.log_error(e, "api_scrape")
        
        return videos
    
    async def _extract_video_from_card(self, card, category: str = "") -> Optional[Dict]:
        """Extract video data from a card element"""
        try:
            # Get link
            link_el = await card.query_selector('a[href*="/video/"]')
            if not link_el:
                return None
            
            video_url = await link_el.get_attribute("href")
            video_id = self._extract_video_id(video_url)
            
            # Get author
            author_el = await card.query_selector('[class*="Author"], [data-e2e="video-author"]')
            author = await author_el.text_content() if author_el else ""
            
            # Get description
            desc_el = await card.query_selector('[class*="Description"], [class*="Caption"]')
            description = await desc_el.text_content() if desc_el else ""
            
            # Get stats
            stats = await self._extract_stats_from_card(card)
            
            # Get thumbnail
            thumb_el = await card.query_selector('img')
            thumbnail = await thumb_el.get_attribute("src") if thumb_el else ""
            
            # Extract hashtags
            hashtags = re.findall(r'#(\w+)', description)
            
            video = TrendingVideo(
                id=generate_id("trend"),
                video_id=video_id,
                author=author.strip().lstrip("@"),
                description=description.strip(),
                hashtags=[f"#{tag}" for tag in hashtags],
                video_url=video_url or "",
                thumbnail_url=thumbnail or "",
                views=stats.get("views", 0),
                likes=stats.get("likes", 0),
                comments=stats.get("comments", 0),
                shares=stats.get("shares", 0)
            )
            
            return video.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting video from card: {e}")
            return None
    
    async def _extract_video_data(self, element) -> Optional[Dict]:
        """Extract detailed video data from element"""
        try:
            # Get video link
            link = await element.query_selector('a[href*="/video/"]')
            if not link:
                return None
            
            video_url = await link.get_attribute("href")
            video_id = self._extract_video_id(video_url)
            
            # Get author info
            author_el = await element.query_selector(
                '[data-e2e="video-author-uniqueid"], '
                '[class*="AuthorTitle"], '
                'a[href*="/@"]'
            )
            author = ""
            if author_el:
                author = (await author_el.text_content() or "").strip().lstrip("@")
            
            # Get description/caption
            desc_el = await element.query_selector(
                '[data-e2e="video-desc"], '
                '[class*="VideoDescription"], '
                '[class*="Caption"]'
            )
            description = ""
            if desc_el:
                description = (await desc_el.text_content() or "").strip()
            
            # Get sound info
            sound_el = await element.query_selector(
                '[data-e2e="video-music"], '
                '[class*="MusicTitle"]'
            )
            sound_name = ""
            if sound_el:
                sound_name = (await sound_el.text_content() or "").strip()
            
            # Get engagement stats
            stats = await self._extract_stats(element)
            
            # Get thumbnail
            thumb_el = await element.query_selector('img[class*="poster"], img[alt]')
            thumbnail = ""
            if thumb_el:
                thumbnail = await thumb_el.get_attribute("src") or ""
            
            # Extract hashtags from description
            hashtags = [f"#{tag}" for tag in re.findall(r'#(\w+)', description)]
            
            video = TrendingVideo(
                id=generate_id("trend"),
                video_id=video_id,
                author=author,
                description=description,
                hashtags=hashtags,
                sound_name=sound_name,
                video_url=video_url or "",
                thumbnail_url=thumbnail,
                views=stats.get("views", 0),
                likes=stats.get("likes", 0),
                comments=stats.get("comments", 0),
                shares=stats.get("shares", 0),
                saves=stats.get("saves", 0)
            )
            
            return video.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting video data: {e}")
            return None
    
    async def _extract_stats(self, element) -> Dict[str, int]:
        """Extract engagement stats from element"""
        stats = {"views": 0, "likes": 0, "comments": 0, "shares": 0, "saves": 0}
        
        stat_selectors = {
            "views": ['[data-e2e="video-views"]', '[class*="ViewCount"]'],
            "likes": ['[data-e2e="like-count"]', '[class*="LikeCount"]', 'strong[data-e2e="like-count"]'],
            "comments": ['[data-e2e="comment-count"]', '[class*="CommentCount"]'],
            "shares": ['[data-e2e="share-count"]', '[class*="ShareCount"]'],
            "saves": ['[data-e2e="undefined-count"]', '[class*="SaveCount"]']
        }
        
        for stat_name, selectors in stat_selectors.items():
            for selector in selectors:
                try:
                    el = await element.query_selector(selector)
                    if el:
                        text = await el.text_content()
                        if text:
                            stats[stat_name] = parse_formatted_number(text)
                            break
                except Exception:
                    continue
        
        return stats
    
    async def _extract_stats_from_card(self, card) -> Dict[str, int]:
        """Extract stats from a card element"""
        return await self._extract_stats(card)
    
    def _parse_api_video(self, item: Dict) -> Optional[Dict]:
        """Parse video data from API response"""
        try:
            author = item.get("author", {})
            stats = item.get("stats", {})
            music = item.get("music", {})
            
            video = TrendingVideo(
                id=generate_id("api"),
                video_id=item.get("id", ""),
                author=author.get("uniqueId", ""),
                author_id=author.get("id", ""),
                description=item.get("desc", ""),
                hashtags=[f"#{c.get('title', '')}" for c in item.get("challenges", [])],
                sound_name=music.get("title", ""),
                sound_id=music.get("id", ""),
                views=stats.get("playCount", 0),
                likes=stats.get("diggCount", 0),
                comments=stats.get("commentCount", 0),
                shares=stats.get("shareCount", 0),
                saves=stats.get("collectCount", 0),
                duration=item.get("video", {}).get("duration", 0),
                posted_at=datetime.fromtimestamp(item.get("createTime", 0)).isoformat(),
                video_url=f"https://www.tiktok.com/@{author.get('uniqueId', '')}/video/{item.get('id', '')}",
                thumbnail_url=item.get("video", {}).get("cover", "")
            )
            
            return video.to_dict()
            
        except Exception as e:
            logger.debug(f"Error parsing API video: {e}")
            return None
    
    def _extract_video_id(self, url: str) -> str:
        """Extract video ID from URL"""
        if not url:
            return ""
        
        match = re.search(r'/video/(\d+)', url)
        return match.group(1) if match else ""
    
    def _deduplicate_videos(self, videos: List[Dict]) -> List[Dict]:
        """Remove duplicate videos based on video_id"""
        seen = set()
        unique = []
        
        for video in videos:
            video_id = video.get("video_id", "")
            if video_id and video_id not in seen:
                seen.add(video_id)
                unique.append(video)
            elif not video_id:
                unique.append(video)
        
        return unique
    
    async def get_trending_topics(self) -> List[Dict]:
        """Extract trending topics from discover page"""
        topics = []
        
        try:
            await self.page.goto(self.DISCOVER_URL, wait_until="networkidle")
            await self.random_delay()
            
            # Find topic sections
            topic_elements = await self.get_all_elements(
                '[class*="TopicCard"], '
                '[class*="TrendingTopic"], '
                '[data-e2e="discover-topic"]'
            )
            
            for element in topic_elements:
                try:
                    name_el = await element.query_selector('h3, [class*="Title"]')
                    name = await name_el.text_content() if name_el else ""
                    
                    count_el = await element.query_selector('[class*="Count"], span')
                    count_text = await count_el.text_content() if count_el else "0"
                    video_count = parse_formatted_number(count_text)
                    
                    if name:
                        topic = TrendingTopic(
                            id=generate_id("topic"),
                            name=name.strip(),
                            video_count=video_count
                        )
                        topics.append(topic.to_dict())
                        
                except Exception as e:
                    logger.debug(f"Error extracting topic: {e}")
            
            self.trending_topics = topics
            logger.info(f"Found {len(topics)} trending topics")
            
        except Exception as e:
            self.log_error(e, "trending_topics")
        
        return topics