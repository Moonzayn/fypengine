"""
Hashtag Scraper
Scrapes trending hashtags and their statistics from TikTok
"""

import asyncio
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base_scraper import BaseScraper, ScraperConfig, ScrapedItem
from .tiktok_api import TikTokAPI
from config.settings import get_settings
from config.constants import PLATFORM_URLS, NICHES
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
class HashtagData(ScrapedItem):
    """Hashtag data structure"""
    name: str = ""
    display_name: str = ""
    view_count: int = 0
    video_count: int = 0
    description: str = ""
    is_trending: bool = False
    trend_direction: str = "stable"  # rising, stable, declining
    category: str = ""
    related_hashtags: List[str] = field(default_factory=list)
    sample_videos: List[Dict] = field(default_factory=list)
    hashtag_url: str = ""
    competition_level: str = "medium"  # low, medium, high
    recommended_for: List[str] = field(default_factory=list)


class HashtagScraper(BaseScraper):
    """
    Scraper for TikTok hashtags
    Collects trending hashtags, their stats, and related data
    """
    
    DISCOVER_URL = PLATFORM_URLS["tiktok"]["trending"]
    HASHTAG_URL = PLATFORM_URLS["tiktok"]["hashtag"]
    
    # Seed hashtags to start discovery
    SEED_HASHTAGS = [
        "fyp", "foryou", "foryoupage", "viral", "trending",
        "tiktok", "xyzbca", "viralvideo", "trend", "explore"
    ]
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        super().__init__(config or ScraperConfig(max_items=30))
        self.api = TikTokAPI()
        self.hashtags: List[HashtagData] = []
        self.discovered_hashtags: set = set()
    
    def get_output_path(self) -> Path:
        return settings.paths.hashtags_file
    
    async def scrape(self) -> List[Dict]:
        """Main scraping method for hashtags"""
        logger.info("Starting hashtag scrape...")
        
        all_hashtags = []
        
        try:
            # Method 1: Scrape discover page for trending hashtags
            discover_hashtags = await self._scrape_discover_hashtags()
            all_hashtags.extend(discover_hashtags)
            
            # Method 2: Analyze seed hashtags and discover related ones
            seed_hashtags = await self._analyze_seed_hashtags()
            all_hashtags.extend(seed_hashtags)
            
            # Method 3: Get niche-specific hashtags
            niche_hashtags = await self._get_niche_hashtags()
            all_hashtags.extend(niche_hashtags)
            
            # Deduplicate
            all_hashtags = self._deduplicate_hashtags(all_hashtags)
            
            # Sort by view count
            all_hashtags = sorted(
                all_hashtags,
                key=lambda x: x.get("view_count", 0),
                reverse=True
            )
            
            # Categorize competition levels
            all_hashtags = self._categorize_competition(all_hashtags)
            
            # Limit results
            all_hashtags = all_hashtags[:self.config.max_items]
            
            self.scraped_data = all_hashtags
            logger.success(f"Scraped {len(all_hashtags)} hashtags")
            
        except Exception as e:
            self.log_error(e, "hashtag_scrape")
        
        return all_hashtags
    
    async def _scrape_discover_hashtags(self) -> List[Dict]:
        """Scrape hashtags from discover page"""
        logger.info("Scraping discover page for hashtags...")
        hashtags = []
        
        try:
            await self.page.goto(self.DISCOVER_URL, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Scroll to load content
            await self.scroll_page(scrolls=3, delay=1.5)
            
            # Find hashtag elements
            hashtag_elements = await self.get_all_elements(
                'a[href*="/tag/"], '
                '[class*="HashtagLink"], '
                '[data-e2e*="hashtag"]'
            )
            
            for element in hashtag_elements[:50]:
                try:
                    hashtag_data = await self._extract_hashtag_from_element(element)
                    if hashtag_data:
                        hashtags.append(hashtag_data)
                except Exception as e:
                    logger.debug(f"Error extracting hashtag: {e}")
            
            # Also extract from video descriptions
            video_elements = await self.get_all_elements('[class*="Description"], [class*="Caption"]')
            for element in video_elements[:30]:
                try:
                    text = await element.text_content()
                    if text:
                        found_tags = re.findall(r'#(\w+)', text)
                        for tag in found_tags:
                            if tag.lower() not in self.discovered_hashtags:
                                self.discovered_hashtags.add(tag.lower())
                except Exception:
                    continue
            
            logger.info(f"Found {len(hashtags)} hashtags from discover page")
            
        except Exception as e:
            self.log_error(e, "discover_hashtags")
        
        return hashtags
    
    async def _analyze_seed_hashtags(self) -> List[Dict]:
        """Analyze seed hashtags and their pages"""
        logger.info("Analyzing seed hashtags...")
        hashtags = []
        
        for tag in self.SEED_HASHTAGS[:10]:
            try:
                hashtag_data = await self._get_hashtag_details(tag)
                if hashtag_data:
                    hashtags.append(hashtag_data)
                
                await self.random_delay(0.5)
                
            except Exception as e:
                logger.debug(f"Error analyzing hashtag {tag}: {e}")
        
        return hashtags
    
    async def _get_niche_hashtags(self) -> List[Dict]:
        """Get hashtags specific to configured niche"""
        logger.info("Getting niche-specific hashtags...")
        hashtags = []
        
        niche = settings.content.default_niche
        niche_config = NICHES.get(niche, NICHES["entertainment"])
        niche_tags = niche_config.get("hashtags", [])
        
        for tag in niche_tags[:5]:
            try:
                clean_tag = tag.lstrip("#")
                hashtag_data = await self._get_hashtag_details(clean_tag)
                if hashtag_data:
                    hashtag_data["category"] = niche
                    hashtags.append(hashtag_data)
                
                await self.random_delay(0.5)
                
            except Exception as e:
                logger.debug(f"Error getting niche hashtag {tag}: {e}")
        
        return hashtags
    
    async def _extract_hashtag_from_element(self, element) -> Optional[Dict]:
        """Extract hashtag data from page element"""
        try:
            # Get hashtag URL and name
            href = await element.get_attribute("href")
            if not href or "/tag/" not in href:
                text = await element.text_content()
                if text and text.startswith("#"):
                    href = f"/tag/{text.lstrip('#')}"
                else:
                    return None
            
            # Extract tag name from URL
            tag_match = re.search(r'/tag/(\w+)', href)
            if not tag_match:
                return None
            
            tag_name = tag_match.group(1)
            
            if tag_name.lower() in self.discovered_hashtags:
                return None
            
            self.discovered_hashtags.add(tag_name.lower())
            
            # Get display text
            display_name = await element.text_content() or f"#{tag_name}"
            
            # Try to get view count from nearby element
            parent = await element.evaluate_handle("el => el.parentElement")
            view_count = 0
            
            if parent:
                count_el = await parent.query_selector('[class*="Count"], span')
                if count_el:
                    count_text = await count_el.text_content()
                    if count_text:
                        view_count = parse_formatted_number(count_text)
            
            hashtag = HashtagData(
                id=generate_id("hash"),
                name=tag_name.lower(),
                display_name=display_name.strip(),
                view_count=view_count,
                is_trending=True,
                hashtag_url=f"https://www.tiktok.com/tag/{tag_name}"
            )
            
            return hashtag.to_dict()
            
        except Exception as e:
            logger.debug(f"Error extracting hashtag from element: {e}")
            return None
    
    async def _get_hashtag_details(self, hashtag: str) -> Optional[Dict]:
        """Get detailed information about a hashtag"""
        try:
            url = f"https://www.tiktok.com/tag/{hashtag}"
            
            await self.page.goto(url, wait_until="networkidle")
            await self.random_delay()
            await self.handle_popups()
            
            # Extract view count
            view_count = 0
            view_selectors = [
                '[data-e2e="challenge-vvcount"]',
                '[class*="StatsCount"]',
                'h2[class*="Count"]',
                'strong'
            ]
            
            for selector in view_selectors:
                try:
                    el = await self.page.query_selector(selector)
                    if el:
                        text = await el.text_content()
                        if text and any(c.isdigit() for c in text):
                            view_count = parse_formatted_number(text)
                            if view_count > 0:
                                break
                except Exception:
                    continue
            
            # Extract description
            description = ""
            desc_selectors = [
                '[data-e2e="challenge-desc"]',
                '[class*="ChallengeDesc"]',
                'p[class*="Description"]'
            ]
            
            for selector in desc_selectors:
                try:
                    el = await self.page.query_selector(selector)
                    if el:
                        description = (await el.text_content() or "").strip()
                        if description:
                            break
                except Exception:
                    continue
            
            # Get video count (approximate from visible videos)
            video_elements = await self.get_all_elements('[class*="DivItemCard"], [class*="VideoCard"]')
            video_count = len(video_elements)
            
            # Get related hashtags from videos
            related = set()
            for element in video_elements[:10]:
                try:
                    desc_el = await element.query_selector('[class*="Description"], [class*="Caption"]')
                    if desc_el:
                        text = await desc_el.text_content()
                        if text:
                            tags = re.findall(r'#(\w+)', text)
                            for tag in tags:
                                if tag.lower() != hashtag.lower():
                                    related.add(f"#{tag.lower()}")
                except Exception:
                    continue
            
            # Get sample videos
            sample_videos = []
            for element in video_elements[:5]:
                try:
                    link = await element.query_selector('a[href*="/video/"]')
                    if link:
                        video_url = await link.get_attribute("href")
                        sample_videos.append({"url": video_url})
                except Exception:
                    continue
            
            # Determine trend direction (simplified - based on view count)
            trend_direction = "stable"
            if view_count > 1_000_000_000:
                trend_direction = "rising"
            elif view_count < 1_000_000:
                trend_direction = "emerging"
            
            hashtag_obj = HashtagData(
                id=generate_id("hash"),
                name=hashtag.lower(),
                display_name=f"#{hashtag}",
                view_count=view_count,
                video_count=video_count,
                description=description,
                is_trending=view_count > 10_000_000,
                trend_direction=trend_direction,
                related_hashtags=list(related)[:10],
                sample_videos=sample_videos,
                hashtag_url=url
            )
            
            logger.debug(f"Got details for #{hashtag}: {format_number(view_count)} views")
            return hashtag_obj.to_dict()
            
        except Exception as e:
            logger.debug(f"Error getting hashtag details for {hashtag}: {e}")
            return None
    
    def _deduplicate_hashtags(self, hashtags: List[Dict]) -> List[Dict]:
        """Remove duplicate hashtags"""
        seen = set()
        unique = []
        
        for hashtag in hashtags:
            name = hashtag.get("name", "").lower()
            if name and name not in seen:
                seen.add(name)
                unique.append(hashtag)
        
        return unique
    
    def _categorize_competition(self, hashtags: List[Dict]) -> List[Dict]:
        """Categorize hashtags by competition level"""
        for hashtag in hashtags:
            view_count = hashtag.get("view_count", 0)
            
            if view_count >= 10_000_000_000:  # 10B+
                hashtag["competition_level"] = "very_high"
                hashtag["recommended_for"] = ["brand_awareness"]
            elif view_count >= 1_000_000_000:  # 1B+
                hashtag["competition_level"] = "high"
                hashtag["recommended_for"] = ["reach", "discovery"]
            elif view_count >= 100_000_000:  # 100M+
                hashtag["competition_level"] = "medium"
                hashtag["recommended_for"] = ["growth", "engagement"]
            elif view_count >= 10_000_000:  # 10M+
                hashtag["competition_level"] = "low"
                hashtag["recommended_for"] = ["niche_targeting", "ranking"]
            else:
                hashtag["competition_level"] = "very_low"
                hashtag["recommended_for"] = ["easy_ranking", "new_niches"]
        
        return hashtags
    
    async def get_hashtag_suggestions(
        self,
        content_description: str,
        count: int = 5
    ) -> List[Dict]:
        """Get hashtag suggestions based on content description"""
        suggestions = []
        
        # Extract keywords from description
        keywords = re.findall(r'\b\w{4,}\b', content_description.lower())
        
        # Match with scraped hashtags
        for hashtag in self.scraped_data:
            name = hashtag.get("name", "").lower()
            
            for keyword in keywords:
                if keyword in name or name in keyword:
                    suggestions.append(hashtag)
                    break
        
        # Sort by optimal mix (view count and competition)
        suggestions = sorted(
            suggestions,
            key=lambda x: (
                x.get("competition_level", "medium") == "medium",
                x.get("view_count", 0)
            ),
            reverse=True
        )
        
        return suggestions[:count]