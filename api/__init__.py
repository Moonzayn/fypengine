"""
TikTok Content Intelligence LITE - API Module
FastAPI backend for dashboard
"""

from .server import app, start_server
from .routes import router

__all__ = [
    'app',
    'start_server',
    'router'
]