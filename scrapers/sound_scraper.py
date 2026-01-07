"""
Sound/Music Scraper
Scrapes trending sounds and music from TikTok
"""

import asyncio
import re
from dataclasses import dataclass, field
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
    format_number
)

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class SoundData(ScrapedItem):
    """Sound/music data structure"""
    sound_id: str = ""
    title: str = ""
    author: str = ""
    album: str = ""
    duration: int = 0
    video_count: int = 0
    is_original: bool = False
    is_trending: bool = False
    cover_url: str = ""
    play_url: str = ""
    sound_url: str = ""
    trend_score: float = 0.0
    usage_growth: str = "stable"
    genre: str = ""
    mood: str = ""
    recommended_for: List[str] = field(default_factory=list)


class SoundScraper(BaseScraper):
    """
    Scraper for TikTok sounds/music
    Collects trending sounds, their stats, and usage data
    """
    
    DISCOVER_URL = PLATFORM_URLS["tiktok"]["trending"]
    SOUND_URL = PLATFORM_URLS["tiktok"]["sound"]
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        super().__init__(config or ScraperConfig(max_items=20))
        self.api = TikTokAPI()
        self.sounds: List[SoundData] = []
        self.discovered_sounds: set = set()
    
    def get_output_path(self) -> Path:
        return settings.paths.sounds_file
    
    async def scrape(self) -> List[Dict]:
        """Main scraping method for sounds"""
        logger.info("Starting sound scrape...")
        
        all_sounds = []
        
        try:
            # Method 1: Extract sounds from FYP videos
            fyp_sounds = await self._scrape_sounds_from_fyp()
            all_sounds.extend(fyp_sounds)
            
            # Method 2: Scrape discover page for featured sounds
            discover_sounds = await self._scrape_discover_sounds()
            all_sounds.extend(discover_sounds)
            
            # Method 3: Get trending sounds from music section
            trending_sounds = await self._scrape_trending_music()
            all_sounds.extend(trending_sounds)
            
            # Deduplicate
            all_sounds = self._deduplicate_sounds(all_sounds)
            
            # Calculate trend scores
            all_sounds = self._calculate_trend_scores(all_sounds)
            
            # Sort by trend score
            all_sounds = sorted(
                all_sounds,
                key=lambda x: x.get("trend_score", 0),
                reverse=True
            )
            
            # Limit results
            all_sounds = all_sounds[:self.config.max_items]
            
            self.scraped_data = all_sounds
            logger.success(f"Scraped {len(all_sounds)} sounds")
            
        except Exception as e:
            self.log_error(e, "sound_scrape")
        
        return all_sounds
    
    async def _scrape_sounds_from_fyp(self) -> List[Dict]:
        """Extract sounds from FYP videos"""
        logger.info("Extracting sounds from FYP...")
        sounds = []
        
        try:
            await self.page.goto(
                PLATFORM_URLS["tiktok"]["base"],
                wait_until="networkidle"
            )
            await self.random_delay()
            await self.handle_popups()
            
            # Scroll to load videos
            await self.scroll_page(scrolls=5, delay=2.0)
            
            # Find sound elements in videos
            video_elements = await self.get_all_elements(
                '[class*="DivItemContainer"], '
                '[data-e2e="recommend-list-item-container"]'
            )
            
            for video in video_elements[:30]:
                try:
                    sound_data = await self._extract_sound_from_video(video)
                    if sound_data:
                        sound_id = sound_data.get("sound_id", "")
                        if sound_id and sound_id not in self.discovered_sounds:
                            self.discovered_sounds.add(sound_id)
                            sounds.append(sound_data)
                except Exception as e:
                    logger.debug(f"Error extracting sound: {e}")
            
            logger.info(f"Found {len(sounds)} sounds from FYP")
            
        except Exception as e:
            self.log_error(e, "fyp_sounds")
        
        return sounds
    
    async def _scrape_discover_sounds(self) -> List[Dict]:
        """Scrape sounds from discover page"""
        logger.info("Scraping discover page for sounds...")
        sounds = []
        
        try:
            await self.page.goto(self.DISCOVER_URL, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Look for music/sound sections
            sound_sections = await self.get_all_elements(
                '[class*="MusicCard"], '
                '[class*="SoundCard"], '
                'a[href*="/music/"]'
            )
            
            for element in sound_sections[:20]:
                try:
                    sound_data = await self._extract_sound_from_element(element)
                    if sound_data:
                        sound_id = sound_data.get("sound_id", "")
                        if sound_id and sound_id not in self.discovered_sounds:
                            self.discovered_sounds.add(sound_id)
                            sounds.append(sound_data)
                except Exception as e:
                    logger.debug(f"Error extracting sound from discover: {e}")
            
            logger.info(f"Found {len(sounds)} sounds from discover")
            
        except Exception as e:
            self.log_error(e, "discover_sounds")
        
        return sounds
    
    async def _scrape_trending_music(self) -> List[Dict]:
        """Scrape trending music section"""
        logger.info("Scraping trending music...")
        sounds = []
        
        try:
            music_url = "https://www.tiktok.com/music"
            await self.page.goto(music_url, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            await self.scroll_page(scrolls=3, delay=1.5)
            
            music_cards = await self.get_all_elements(
                '[class*="MusicCard"], '
                '[class*="DivMusicItemContainer"], '
                'a[href*="/music/"]'
            )
            
            for card in music_cards[:20]:
                try:
                    sound_data = await self._extract_sound_from_card(card)
                    if sound_data:
                        sound_id = sound_data.get("sound_id", "")
                        if sound_id and sound_id not in self.discovered_sounds:
                            self.discovered_sounds.add(sound_id)
                            sounds.append(sound_data)
                except Exception as e:
                    logger.debug(f"Error extracting music card: {e}")
            
            logger.info(f"Found {len(sounds)} trending music tracks")
            
        except Exception as e:
            logger.debug(f"Could not access trending music: {e}")
        
        return sounds
    
    async def _extract_sound_from_video(self, video_element) -> Optional[Dict]:
        """Extract sound data from a video element"""
        try:
            sound_link = await video_element.query_selector(
                'a[href*="/music/"], '
                '[data-e2e="video-music"], '
                '[class*="MusicInfoContainer"] a'
            )
            
            if not sound_link:
                return None
            
            href = await sound_link.get_attribute("href")
            sound_name = await sound_link.text_content()
            
            if not href:
                return None
            
            sound_id = self._extract_sound_id(href)
            if not sound_id:
                return None
            
            author = ""
            author_el = await video_element.query_selector(
                '[class*="MusicAuthor"], '
                '[class*="music-author"]'
            )
            if author_el:
                author = (await author_el.text_content() or "").strip()
            
            is_original = "original" in (sound_name or "").lower()
            
            sound = SoundData(
                id=generate_id("sound"),
                sound_id=sound_id,
                title=(sound_name or "").strip(),
                author=author,
                is_original=is_original,
                is_trending=True,
                sound_url=href if href.startswith("http") else f"https://www.tiktok.com{href}"
            )
            
            return sound.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting sound from video: {e}")
            return None
    
    async def _extract_sound_from_element(self, element) -> Optional[Dict]:
        """Extract sound data from a generic element"""
        try:
            href = await element.get_attribute("href")
            if not href or "/music/" not in href:
                return None
            
            sound_id = self._extract_sound_id(href)
            if not sound_id:
                return None
            
            title_el = await element.query_selector('[class*="Title"], h3, span')
            title = ""
            if title_el:
                title = (await title_el.text_content() or "").strip()
            
            if not title:
                title = await element.text_content() or ""
                title = title.strip()
            
            video_count = 0
            count_el = await element.query_selector('[class*="Count"], [class*="VideoNum"]')
            if count_el:
                count_text = await count_el.text_content()
                if count_text:
                    video_count = parse_formatted_number(count_text)
            
            sound = SoundData(
                id=generate_id("sound"),
                sound_id=sound_id,
                title=title,
                video_count=video_count,
                is_trending=True,
                sound_url=href if href.startswith("http") else f"https://www.tiktok.com{href}"
            )
            
            return sound.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting sound from element: {e}")
            return None
    
    async def _extract_sound_from_card(self, card) -> Optional[Dict]:
        """Extract sound data from a music card"""
        try:
            link = await card.query_selector('a[href*="/music/"]')
            href = ""
            if link:
                href = await link.get_attribute("href") or ""
            else:
                href = await card.get_attribute("href") or ""
            
            if not href:
                return None
            
            sound_id = self._extract_sound_id(href)
            if not sound_id:
                return None
            
            title = ""
            title_el = await card.query_selector('[class*="Title"], [class*="MusicName"], h3')
            if title_el:
                title = (await title_el.text_content() or "").strip()
            
            author = ""
            author_el = await card.query_selector('[class*="Author"], [class*="ArtistName"]')
            if author_el:
                author = (await author_el.text_content() or "").strip()
            
            cover_url = ""
            img_el = await card.query_selector('img')
            if img_el:
                cover_url = await img_el.get_attribute("src") or ""
            
            video_count = 0
            count_el = await card.query_selector('[class*="Count"], [class*="VideoNum"]')
            if count_el:
                count_text = await count_el.text_content()
                if count_text:
                    video_count = parse_formatted_number(count_text)
            
            sound = SoundData(
                id=generate_id("sound"),
                sound_id=sound_id,
                title=title,
                author=author,
                video_count=video_count,
                cover_url=cover_url,
                is_trending=True,
                sound_url=href if href.startswith("http") else f"https://www.tiktok.com{href}"
            )
            
            return sound.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting sound from card: {e}")
            return None
    
    def _extract_sound_id(self, url: str) -> str:
        """Extract sound ID from URL"""
        if not url:
            return ""
        
        match = re.search(r'/music/[^/]+-(\d+)', url)
        if match:
            return match.group(1)
        
        match = re.search(r'/music/(\d+)', url)
        if match:
            return match.group(1)
        
        return ""
    
    def _deduplicate_sounds(self, sounds: List[Dict]) -> List[Dict]:
        """Remove duplicate sounds"""
        seen = set()
        unique = []
        
        for sound in sounds:
            sound_id = sound.get("sound_id", "")
            if sound_id and sound_id not in seen:
                seen.add(sound_id)
                unique.append(sound)
        
        return unique
    
    def _calculate_trend_scores(self, sounds: List[Dict]) -> List[Dict]:
        """Calculate trend scores for sounds"""
        if not sounds:
            return sounds
        
        max_videos = max(s.get("video_count", 1) for s in sounds)
        if max_videos == 0:
            max_videos = 1
        
        for sound in sounds:
            video_count = sound.get("video_count", 0)
            
            count_score = (video_count / max_videos) * 50
            trending_bonus = 20 if sound.get("is_trending", False) else 0
            original_bonus = 10 if sound.get("is_original", False) else 0
            author_bonus = 10 if sound.get("author", "") else 0
            cover_bonus = 10 if sound.get("cover_url", "") else 0
            
            trend_score = count_score + trending_bonus + original_bonus + author_bonus + cover_bonus
            sound["trend_score"] = round(min(trend_score, 100), 1)
            
            if video_count > 100000:
                sound["usage_growth"] = "viral"
            elif video_count > 10000:
                sound["usage_growth"] = "rising"
            elif video_count > 1000:
                sound["usage_growth"] = "growing"
            else:
                sound["usage_growth"] = "emerging"
            
            if sound["usage_growth"] == "viral":
                sound["recommended_for"] = ["trending_content", "reach"]
            elif sound["usage_growth"] == "rising":
                sound["recommended_for"] = ["growth", "discovery"]
            else:
                sound["recommended_for"] = ["early_adoption", "uniqueness"]
        
        return sounds
    
    async def get_sound_details(self, sound_id: str) -> Optional[Dict]:
        """Get detailed information about a specific sound"""
        try:
            url = f"https://www.tiktok.com/music/-{sound_id}"
            
            await self.page.goto(url, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Extract title
            title = await self.safe_get_text(
                '[data-e2e="music-title"], [class*="MusicTitle"], h1'
            )
            
            # Extract author
            author = await self.safe_get_text(
                '[data-e2e="music-author"], [class*="MusicAuthor"]'
            )
            
            # Extract video count
            video_count_text = await self.safe_get_text(
                '[data-e2e="music-video-count"], [class*="VideoCount"]'
            )
            video_count = parse_formatted_number(video_count_text)
            
            # Get cover image
            cover_url = await self.safe_get_attribute(
                '[class*="MusicCover"] img, [class*="CoverImage"] img',
                'src'
            )
            
            # Get album name if available
            album = await self.safe_get_text(
                '[class*="AlbumName"], [data-e2e="music-album"]'
            )
            
            # Get duration
            duration_text = await self.safe_get_text(
                '[class*="Duration"], [data-e2e="music-duration"]'
            )
            duration = self._parse_duration(duration_text)
            
            # Check if original sound
            is_original = "original" in title.lower() if title else False
            
            # Get sample videos using this sound
            sample_videos = await self._get_sample_videos_for_sound()
            
            # Analyze genre/mood from videos
            genre, mood = await self._analyze_sound_characteristics(sample_videos)
            
            sound = SoundData(
                id=generate_id("sound"),
                sound_id=sound_id,
                title=title,
                author=author,
                album=album,
                duration=duration,
                video_count=video_count,
                is_original=is_original,
                is_trending=video_count > 10000,
                cover_url=cover_url,
                sound_url=url,
                genre=genre,
                mood=mood
            )
            
            logger.info(f"Got details for sound {sound_id}: {title}")
            return sound.to_dict()
            
        except Exception as e:
            self.log_error(e, f"get_sound_details_{sound_id}")
            return None
    
    async def _get_sample_videos_for_sound(self, limit: int = 5) -> List[Dict]:
        """Get sample videos using current sound"""
        videos = []
        
        try:
            video_elements = await self.get_all_elements(
                '[class*="DivItemCard"], [class*="VideoCard"]'
            )
            
            for element in video_elements[:limit]:
                try:
                    link = await element.query_selector('a[href*="/video/"]')
                    if link:
                        href = await link.get_attribute("href")
                        
                        # Get view count
                        views_el = await element.query_selector('[class*="ViewCount"]')
                        views = 0
                        if views_el:
                            views_text = await views_el.text_content()
                            views = parse_formatted_number(views_text or "0")
                        
                        videos.append({
                            "url": href,
                            "views": views
                        })
                except Exception:
                    continue
                    
        except Exception as e:
            logger.debug(f"Error getting sample videos: {e}")
        
        return videos
    
    async def _analyze_sound_characteristics(
        self,
        sample_videos: List[Dict]
    ) -> tuple:
        """Analyze genre and mood based on video content"""
        # Default values
        genre = "general"
        mood = "energetic"
        
        # This could be enhanced with ML/AI analysis
        # For now, return defaults
        return genre, mood
    
    def _parse_duration(self, duration_text: str) -> int:
        """Parse duration string to seconds"""
        if not duration_text:
            return 0
        
        try:
            # Format: "0:30" or "1:30"
            parts = duration_text.strip().split(":")
            if len(parts) == 2:
                minutes = int(parts[0])
                seconds = int(parts[1])
                return minutes * 60 + seconds
            elif len(parts) == 1:
                return int(parts[0])
        except Exception:
            pass
        
        return 0
    
    async def search_sounds(
        self,
        query: str,
        limit: int = 10
    ) -> List[Dict]:
        """Search for sounds by keyword"""
        sounds = []
        
        try:
            search_url = f"https://www.tiktok.com/search/music?q={query}"
            
            await self.page.goto(search_url, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Scroll to load results
            await self.scroll_page(scrolls=2, delay=1.5)
            
            # Find music results
            music_elements = await self.get_all_elements(
                '[class*="MusicCard"], [class*="SearchMusicItem"], a[href*="/music/"]'
            )
            
            for element in music_elements[:limit]:
                try:
                    sound_data = await self._extract_sound_from_element(element)
                    if sound_data:
                        sounds.append(sound_data)
                except Exception as e:
                    logger.debug(f"Error extracting search result: {e}")
            
            logger.info(f"Found {len(sounds)} sounds for query: {query}")
            
        except Exception as e:
            self.log_error(e, f"search_sounds_{query}")
        
        return sounds
    
    def get_recommended_sounds(
        self,
        content_type: str = "general",
        mood: str = "any",
        limit: int = 5
    ) -> List[Dict]:
        """Get recommended sounds based on content type and mood"""
        recommendations = []
        
        for sound in self.scraped_data:
            score = 0
            
            # Score based on trend
            if sound.get("is_trending"):
                score += 30
            
            # Score based on usage growth
            growth = sound.get("usage_growth", "stable")
            if growth == "rising":
                score += 25
            elif growth == "growing":
                score += 15
            elif growth == "emerging":
                score += 20  # Good for early adoption
            
            # Score based on video count (not too viral, not too unknown)
            video_count = sound.get("video_count", 0)
            if 1000 <= video_count <= 100000:
                score += 20  # Sweet spot
            elif video_count < 1000:
                score += 10
            
            # Add genre/mood matching if available
            if sound.get("genre") == content_type:
                score += 15
            if sound.get("mood") == mood or mood == "any":
                score += 10
            
            sound["recommendation_score"] = score
            recommendations.append(sound)
        
        # Sort by recommendation score
        recommendations = sorted(
            recommendations,
            key=lambda x: x.get("recommendation_score", 0),
            reverse=True
        )
        
        return recommendations[:limit]