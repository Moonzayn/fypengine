"""
Base Scraper Class
Foundation for all TikTok scrapers
"""

import asyncio
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.async_api import async_playwright, Browser, Page, BrowserContext

from config.settings import get_settings
from config.constants import BROWSER_CONFIG, RATE_LIMITS
from utils.file_handler import JSONHandler, FileHandler
from utils.logger import get_logger
from utils.helpers import generate_id, timestamp_iso, retry_async

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class ScraperConfig:
    """Configuration for scrapers"""
    headless: bool = True
    timeout: int = 30000
    max_retries: int = 3
    delay_min: float = 1.0
    delay_max: float = 3.0
    max_items: int = 50
    proxy: Optional[str] = None
    user_agent: Optional[str] = None
    viewport_width: int = 1920
    viewport_height: int = 1080
    
    def __post_init__(self):
        if self.user_agent is None:
            self.user_agent = random.choice(BROWSER_CONFIG["user_agents"])


@dataclass
class ScrapedItem:
    """Base class for scraped items"""
    id: str = field(default_factory=lambda: generate_id("item"))
    scraped_at: str = field(default_factory=timestamp_iso)
    source: str = "tiktok"
    raw_data: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "scraped_at": self.scraped_at,
            "source": self.source,
            **{k: v for k, v in self.__dict__.items() if k not in ["id", "scraped_at", "source", "raw_data"]}
        }


class BaseScraper(ABC):
    """
    Base class for all scrapers
    Provides common functionality for browser automation and data extraction
    """
    
    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or ScraperConfig()
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self._is_initialized = False
        
        # Data storage
        self.scraped_data: List[Dict] = []
        self.errors: List[Dict] = []
        
        # Rate limiting
        self._last_request_time = 0
        self._request_count = 0
    
    async def initialize(self):
        """Initialize browser and page"""
        if self._is_initialized:
            return
        
        try:
            logger.info(f"Initializing {self.__class__.__name__}...")
            
            self.playwright = await async_playwright().start()
            
            # Launch browser
            launch_options = {
                "headless": self.config.headless,
                "args": [
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-web-security",
                    "--disable-features=IsolateOrigins,site-per-process"
                ]
            }
            
            if self.config.proxy:
                launch_options["proxy"] = {"server": self.config.proxy}
            
            self.browser = await self.playwright.chromium.launch(**launch_options)
            
            # Create context with anti-detection
            context_options = {
                "viewport": {
                    "width": self.config.viewport_width,
                    "height": self.config.viewport_height
                },
                "user_agent": self.config.user_agent,
                "locale": "en-US",
                "timezone_id": "America/New_York",
                "permissions": ["geolocation"],
                "geolocation": {"latitude": 40.7128, "longitude": -74.0060},
                "color_scheme": "dark"
            }
            
            self.context = await self.browser.new_context(**context_options)
            
            # Add anti-detection scripts
            await self.context.add_init_script("""
                // Override navigator.webdriver
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                
                // Override plugins
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
                
                // Override languages
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
                
                // Override chrome
                window.chrome = {
                    runtime: {}
                };
                
                // Override permissions
                const originalQuery = window.navigator.permissions.query;
                window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );
            """)
            
            self.page = await self.context.new_page()
            
            # Set default timeout
            self.page.set_default_timeout(self.config.timeout)
            
            self._is_initialized = True
            logger.success(f"{self.__class__.__name__} initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize scraper: {e}")
            raise
    
    async def close(self):
        """Close browser and cleanup"""
        try:
            if self.page:
                await self.page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            
            self._is_initialized = False
            logger.info(f"{self.__class__.__name__} closed")
            
        except Exception as e:
            logger.error(f"Error closing scraper: {e}")
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def random_delay(self, multiplier: float = 1.0):
        """Add random delay between requests"""
        delay = random.uniform(
            self.config.delay_min * multiplier,
            self.config.delay_max * multiplier
        )
        await asyncio.sleep(delay)
    
    async def wait_for_page_load(self):
        """Wait for page to fully load"""
        try:
            await self.page.wait_for_load_state("networkidle", timeout=self.config.timeout)
        except Exception:
            await self.page.wait_for_load_state("domcontentloaded")
    
    async def scroll_page(self, scrolls: int = 3, delay: float = 1.0):
        """Scroll page to load dynamic content"""
        for i in range(scrolls):
            await self.page.evaluate("window.scrollBy(0, window.innerHeight)")
            await asyncio.sleep(delay)
            logger.debug(f"Scrolled {i + 1}/{scrolls}")
    
    async def scroll_to_bottom(self, max_scrolls: int = 10, delay: float = 1.0):
        """Scroll to bottom of page"""
        previous_height = 0
        scroll_count = 0
        
        while scroll_count < max_scrolls:
            current_height = await self.page.evaluate("document.body.scrollHeight")
            
            if current_height == previous_height:
                break
            
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(delay)
            
            previous_height = current_height
            scroll_count += 1
            logger.debug(f"Scroll {scroll_count}/{max_scrolls}")
    
    async def safe_click(self, selector: str, timeout: int = 5000) -> bool:
        """Safely click element if exists"""
        try:
            element = await self.page.wait_for_selector(selector, timeout=timeout)
            if element:
                await element.click()
                return True
        except Exception:
            pass
        return False
    
    async def safe_get_text(self, selector: str, default: str = "") -> str:
        """Safely get text content from element"""
        try:
            element = await self.page.query_selector(selector)
            if element:
                return (await element.text_content() or default).strip()
        except Exception:
            pass
        return default
    
    async def safe_get_attribute(self, selector: str, attribute: str, default: str = "") -> str:
        """Safely get attribute from element"""
        try:
            element = await self.page.query_selector(selector)
            if element:
                return (await element.get_attribute(attribute) or default).strip()
        except Exception:
            pass
        return default
    
    async def get_all_elements(self, selector: str) -> List:
        """Get all elements matching selector"""
        try:
            return await self.page.query_selector_all(selector)
        except Exception:
            return []
    
    async def handle_popups(self):
        """Handle common popups and modals"""
        popup_selectors = [
            '[data-e2e="modal-close-inner-button"]',
            'button[aria-label="Close"]',
            '.close-button',
            '[class*="CloseButton"]',
            '[class*="modal-close"]'
        ]
        
        for selector in popup_selectors:
            await self.safe_click(selector, timeout=1000)
    
    async def bypass_captcha(self) -> bool:
        """Attempt to bypass captcha (basic)"""
        captcha_selectors = [
            '[class*="captcha"]',
            '#captcha',
            '[data-testid="captcha"]'
        ]
        
        for selector in captcha_selectors:
            try:
                element = await self.page.query_selector(selector)
                if element:
                    logger.warning("Captcha detected - manual intervention may be required")
                    # Wait for manual solving
                    await asyncio.sleep(30)
                    return True
            except Exception:
                pass
        
        return False
    
    async def take_screenshot(self, name: str = "screenshot"):
        """Take screenshot for debugging"""
        path = Path(settings.paths.cache_dir) / f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        await self.page.screenshot(path=str(path))
        logger.debug(f"Screenshot saved: {path}")
        return path
    
    def log_error(self, error: Exception, context: str = ""):
        """Log error with context"""
        error_entry = {
            "timestamp": timestamp_iso(),
            "error": str(error),
            "type": type(error).__name__,
            "context": context,
            "scraper": self.__class__.__name__
        }
        self.errors.append(error_entry)
        logger.error(f"[{context}] {error}")
    
    @abstractmethod
    async def scrape(self) -> List[Dict]:
        """Main scraping method - must be implemented by subclasses"""
        pass
    
    @abstractmethod
    def get_output_path(self) -> Path:
        """Get output file path - must be implemented by subclasses"""
        pass
    
    async def save_results(self, data: Optional[List[Dict]] = None) -> Path:
        """Save scraped results to JSON file"""
        data = data or self.scraped_data
        output_path = self.get_output_path()
        
        # Add metadata
        output = {
            "scraped_at": timestamp_iso(),
            "scraper": self.__class__.__name__,
            "count": len(data),
            "data": data
        }
        
        JSONHandler.save(output_path, output)
        logger.success(f"Saved {len(data)} items to {output_path}")
        return output_path
    
    async def run(self) -> List[Dict]:
        """Run full scraping pipeline"""
        try:
            await self.initialize()
            data = await self.scrape()
            await self.save_results(data)
            return data
        finally:
            await self.close()