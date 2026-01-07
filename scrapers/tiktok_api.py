"""
TikTok API Wrapper and Session Manager
Handles API calls and session management
"""

import asyncio
import hashlib
import time
import random
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

import httpx
from playwright.async_api import async_playwright, Page

from config.settings import get_settings
from config.constants import BROWSER_CONFIG, PLATFORM_URLS
from utils.logger import get_logger
from utils.helpers import retry_async, generate_id

logger = get_logger(__name__)
settings = get_settings()


class TikTokSession:
    """Manages TikTok session and cookies"""
    
    def __init__(self):
        self.session_id = settings.tiktok.session_id
        self.cookies: Dict[str, str] = {}
        self.headers: Dict[str, str] = {}
        self._initialized = False
    
    def _generate_device_id(self) -> str:
        """Generate a device ID"""
        return str(random.randint(10**18, 10**19 - 1))
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers for requests"""
        return {
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Pragma": "no-cache",
            "Sec-Ch-Ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "empty",
            "Sec-Fetch-Mode": "cors",
            "Sec-Fetch-Site": "same-origin",
            "User-Agent": random.choice(BROWSER_CONFIG["user_agents"])
        }
    
    def _get_default_cookies(self) -> Dict[str, str]:
        """Get default cookies"""
        device_id = self._generate_device_id()
        return {
            "tt_webid_v2": device_id,
            "tt_webid": device_id,
            "ttwid": "",
            "tt_csrf_token": "",
            "s_v_web_id": f"verify_{hashlib.md5(str(time.time()).encode()).hexdigest()[:16]}",
        }
    
    async def initialize(self, page: Optional[Page] = None):
        """Initialize session with cookies from browser"""
        if self._initialized:
            return
        
        self.headers = self._get_default_headers()
        self.cookies = self._get_default_cookies()
        
        if page:
            try:
                # Get cookies from browser
                browser_cookies = await page.context.cookies()
                for cookie in browser_cookies:
                    self.cookies[cookie["name"]] = cookie["value"]
                logger.debug(f"Loaded {len(browser_cookies)} cookies from browser")
            except Exception as e:
                logger.warning(f"Could not get cookies from browser: {e}")
        
        # Add session ID if available
        if self.session_id:
            self.cookies["sessionid"] = self.session_id
        
        self._initialized = True
        logger.info("TikTok session initialized")
    
    def get_cookie_string(self) -> str:
        """Get cookies as string for requests"""
        return "; ".join([f"{k}={v}" for k, v in self.cookies.items() if v])


class TikTokAPI:
    """
    TikTok API Client
    Handles API requests with proper signatures and headers
    """
    
    BASE_URL = "https://www.tiktok.com"
    API_URL = "https://www.tiktok.com/api"
    
    def __init__(self):
        self.session = TikTokSession()
        self.client: Optional[httpx.AsyncClient] = None
        self._rate_limit_remaining = 100
        self._rate_limit_reset = 0
    
    async def initialize(self, page: Optional[Page] = None):
        """Initialize API client"""
        await self.session.initialize(page)
        
        self.client = httpx.AsyncClient(
            headers=self.session.headers,
            cookies=self.session.cookies,
            timeout=30.0,
            follow_redirects=True
        )
        
        logger.info("TikTok API client initialized")
    
    async def close(self):
        """Close API client"""
        if self.client:
            await self.client.aclose()
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    def _build_url(self, endpoint: str, params: Optional[Dict] = None) -> str:
        """Build full URL with parameters"""
        url = f"{self.API_URL}/{endpoint}"
        if params:
            url += "?" + urlencode(params)
        return url
    
    @retry_async(max_retries=3, delay=2.0)
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make API request with retry"""
        url = self._build_url(endpoint, params)
        
        try:
            if method.upper() == "GET":
                response = await self.client.get(url)
            elif method.upper() == "POST":
                response = await self.client.post(url, json=data)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                logger.warning("Rate limited - waiting before retry")
                await asyncio.sleep(60)
            raise
    
    async def get_trending_videos(
        self,
        count: int = 30,
        cursor: int = 0
    ) -> List[Dict]:
        """Get trending videos from For You page"""
        params = {
            "count": min(count, 30),
            "cursor": cursor,
            "from_page": "fyp"
        }
        
        try:
            result = await self._request("GET", "recommend/item_list", params)
            return result.get("itemList", [])
        except Exception as e:
            logger.error(f"Error getting trending videos: {e}")
            return []
    
    async def get_hashtag_info(self, hashtag: str) -> Dict[str, Any]:
        """Get information about a hashtag"""
        params = {
            "challengeName": hashtag.lstrip("#")
        }
        
        try:
            result = await self._request("GET", "challenge/detail", params)
            return result.get("challengeInfo", {})
        except Exception as e:
            logger.error(f"Error getting hashtag info for {hashtag}: {e}")
            return {}
    
    async def get_hashtag_videos(
        self,
        hashtag: str,
        count: int = 30,
        cursor: int = 0
    ) -> List[Dict]:
        """Get videos for a hashtag"""
        # First get challenge ID
        info = await self.get_hashtag_info(hashtag)
        challenge_id = info.get("challenge", {}).get("id")
        
        if not challenge_id:
            return []
        
        params = {
            "challengeID": challenge_id,
            "count": min(count, 30),
            "cursor": cursor
        }
        
        try:
            result = await self._request("GET", "challenge/item_list", params)
            return result.get("itemList", [])
        except Exception as e:
            logger.error(f"Error getting hashtag videos: {e}")
            return []
    
    async def get_sound_info(self, sound_id: str) -> Dict[str, Any]:
        """Get information about a sound"""
        params = {
            "musicId": sound_id
        }
        
        try:
            result = await self._request("GET", "music/detail", params)
            return result.get("musicInfo", {})
        except Exception as e:
            logger.error(f"Error getting sound info: {e}")
            return {}
    
    async def get_sound_videos(
        self,
        sound_id: str,
        count: int = 30,
        cursor: int = 0
    ) -> List[Dict]:
        """Get videos using a sound"""
        params = {
            "musicID": sound_id,
            "count": min(count, 30),
            "cursor": cursor
        }
        
        try:
            result = await self._request("GET", "music/item_list", params)
            return result.get("itemList", [])
        except Exception as e:
            logger.error(f"Error getting sound videos: {e}")
            return []
    
    async def get_user_info(self, username: str) -> Dict[str, Any]:
        """Get user profile information"""
        params = {
            "uniqueId": username.lstrip("@"),
            "secUid": ""
        }
        
        try:
            result = await self._request("GET", "user/detail", params)
            return result.get("userInfo", {})
        except Exception as e:
            logger.error(f"Error getting user info for {username}: {e}")
            return {}
    
    async def get_user_videos(
        self,
        username: str,
        count: int = 30,
        cursor: int = 0
    ) -> List[Dict]:
        """Get videos from a user"""
        # First get user info for secUid
        user_info = await self.get_user_info(username)
        sec_uid = user_info.get("user", {}).get("secUid")
        
        if not sec_uid:
            return []
        
        params = {
            "secUid": sec_uid,
            "count": min(count, 30),
            "cursor": cursor
        }
        
        try:
            result = await self._request("GET", "post/item_list", params)
            return result.get("itemList", [])
        except Exception as e:
            logger.error(f"Error getting user videos: {e}")
            return []
    
    async def search(
        self,
        query: str,
        search_type: str = "general",
        count: int = 30,
        cursor: int = 0
    ) -> List[Dict]:
        """Search TikTok"""
        params = {
            "keyword": query,
            "count": min(count, 30),
            "cursor": cursor,
            "search_id": generate_id("search")
        }
        
        endpoint_map = {
            "general": "search/general/full",
            "user": "search/user/full",
            "video": "search/item/full"
        }
        
        endpoint = endpoint_map.get(search_type, "search/general/full")
        
        try:
            result = await self._request("GET", endpoint, params)
            return result.get("data", [])
        except Exception as e:
            logger.error(f"Error searching: {e}")
            return []