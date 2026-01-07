"""
File Handler Utilities
Handles all file operations for JSON, video, and general files
"""

import os
import json
import shutil
import asyncio
import aiofiles
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from dataclasses import dataclass, asdict
import hashlib

from .logger import get_logger

logger = get_logger(__name__)


class FileHandler:
    """Base file handler for general file operations"""
    
    @staticmethod
    def ensure_dir(path: Union[str, Path]) -> Path:
        """Ensure directory exists, create if not"""
        path = Path(path)
        if path.suffix:  # If it's a file path, get parent
            path = path.parent
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @staticmethod
    def file_exists(path: Union[str, Path]) -> bool:
        """Check if file exists"""
        return Path(path).exists()
    
    @staticmethod
    def get_file_size(path: Union[str, Path]) -> int:
        """Get file size in bytes"""
        return Path(path).stat().st_size if Path(path).exists() else 0
    
    @staticmethod
    def get_file_size_mb(path: Union[str, Path]) -> float:
        """Get file size in megabytes"""
        return FileHandler.get_file_size(path) / (1024 * 1024)
    
    @staticmethod
    def get_file_extension(path: Union[str, Path]) -> str:
        """Get file extension"""
        return Path(path).suffix.lower()
    
    @staticmethod
    def get_file_name(path: Union[str, Path], with_extension: bool = True) -> str:
        """Get file name"""
        p = Path(path)
        return p.name if with_extension else p.stem
    
    @staticmethod
    def copy_file(src: Union[str, Path], dst: Union[str, Path]) -> Path:
        """Copy file to destination"""
        src, dst = Path(src), Path(dst)
        FileHandler.ensure_dir(dst)
        shutil.copy2(src, dst)
        logger.debug(f"Copied {src} to {dst}")
        return dst
    
    @staticmethod
    def move_file(src: Union[str, Path], dst: Union[str, Path]) -> Path:
        """Move file to destination"""
        src, dst = Path(src), Path(dst)
        FileHandler.ensure_dir(dst)
        shutil.move(str(src), str(dst))
        logger.debug(f"Moved {src} to {dst}")
        return dst
    
    @staticmethod
    def delete_file(path: Union[str, Path]) -> bool:
        """Delete file if exists"""
        path = Path(path)
        if path.exists():
            path.unlink()
            logger.debug(f"Deleted {path}")
            return True
        return False
    
    @staticmethod
    def list_files(
        directory: Union[str, Path],
        pattern: str = "*",
        recursive: bool = False
    ) -> List[Path]:
        """List files in directory matching pattern"""
        directory = Path(directory)
        if not directory.exists():
            return []
        
        if recursive:
            return list(directory.rglob(pattern))
        return list(directory.glob(pattern))
    
    @staticmethod
    def get_file_hash(path: Union[str, Path], algorithm: str = "md5") -> str:
        """Get file hash"""
        path = Path(path)
        hash_func = hashlib.new(algorithm)
        
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    @staticmethod
    def read_text(path: Union[str, Path], encoding: str = "utf-8") -> str:
        """Read text file"""
        with open(path, "r", encoding=encoding) as f:
            return f.read()
    
    @staticmethod
    def write_text(
        path: Union[str, Path],
        content: str,
        encoding: str = "utf-8"
    ) -> Path:
        """Write text file"""
        path = Path(path)
        FileHandler.ensure_dir(path)
        with open(path, "w", encoding=encoding) as f:
            f.write(content)
        logger.debug(f"Written text to {path}")
        return path
    
    @staticmethod
    async def read_text_async(
        path: Union[str, Path],
        encoding: str = "utf-8"
    ) -> str:
        """Read text file asynchronously"""
        async with aiofiles.open(path, "r", encoding=encoding) as f:
            return await f.read()
    
    @staticmethod
    async def write_text_async(
        path: Union[str, Path],
        content: str,
        encoding: str = "utf-8"
    ) -> Path:
        """Write text file asynchronously"""
        path = Path(path)
        FileHandler.ensure_dir(path)
        async with aiofiles.open(path, "w", encoding=encoding) as f:
            await f.write(content)
        return path


class JSONHandler:
    """Handler for JSON file operations"""
    
    @staticmethod
    def load(path: Union[str, Path], default: Any = None) -> Any:
        """Load JSON file"""
        path = Path(path)
        
        if not path.exists():
            logger.warning(f"JSON file not found: {path}, returning default")
            return default if default is not None else []
        
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.debug(f"Loaded JSON from {path}")
                return data
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error in {path}: {e}")
            return default if default is not None else []
        except Exception as e:
            logger.error(f"Error loading JSON {path}: {e}")
            return default if default is not None else []
    
    @staticmethod
    def save(
        path: Union[str, Path],
        data: Any,
        indent: int = 2,
        ensure_ascii: bool = False
    ) -> Path:
        """Save data to JSON file"""
        path = Path(path)
        FileHandler.ensure_dir(path)
        
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=indent, ensure_ascii=ensure_ascii, default=str)
            logger.debug(f"Saved JSON to {path}")
            return path
        except Exception as e:
            logger.error(f"Error saving JSON to {path}: {e}")
            raise
    
    @staticmethod
    async def load_async(path: Union[str, Path], default: Any = None) -> Any:
        """Load JSON file asynchronously"""
        path = Path(path)
        
        if not path.exists():
            return default if default is not None else []
        
        try:
            async with aiofiles.open(path, "r", encoding="utf-8") as f:
                content = await f.read()
                return json.loads(content)
        except Exception as e:
            logger.error(f"Error loading JSON async {path}: {e}")
            return default if default is not None else []
    
    @staticmethod
    async def save_async(
        path: Union[str, Path],
        data: Any,
        indent: int = 2
    ) -> Path:
        """Save data to JSON file asynchronously"""
        path = Path(path)
        FileHandler.ensure_dir(path)
        
        try:
            content = json.dumps(data, indent=indent, ensure_ascii=False, default=str)
            async with aiofiles.open(path, "w", encoding="utf-8") as f:
                await f.write(content)
            return path
        except Exception as e:
            logger.error(f"Error saving JSON async to {path}: {e}")
            raise
    
    @staticmethod
    def append(path: Union[str, Path], item: Any) -> Path:
        """Append item to JSON array file"""
        path = Path(path)
        data = JSONHandler.load(path, default=[])
        
        if not isinstance(data, list):
            data = [data]
        
        data.append(item)
        return JSONHandler.save(path, data)
    
    @staticmethod
    def update(
        path: Union[str, Path],
        key: str,
        value: Any
    ) -> Path:
        """Update key in JSON object file"""
        path = Path(path)
        data = JSONHandler.load(path, default={})
        
        if not isinstance(data, dict):
            data = {}
        
        data[key] = value
        return JSONHandler.save(path, data)
    
    @staticmethod
    def merge(path: Union[str, Path], new_data: Dict) -> Path:
        """Merge new data into existing JSON object"""
        path = Path(path)
        data = JSONHandler.load(path, default={})
        
        if isinstance(data, dict) and isinstance(new_data, dict):
            data.update(new_data)
        
        return JSONHandler.save(path, data)
    
    @staticmethod
    def find_by_id(
        path: Union[str, Path],
        id_value: Any,
        id_field: str = "id"
    ) -> Optional[Dict]:
        """Find item by ID in JSON array"""
        data = JSONHandler.load(path, default=[])
        
        if not isinstance(data, list):
            return None
        
        for item in data:
            if isinstance(item, dict) and item.get(id_field) == id_value:
                return item
        
        return None
    
    @staticmethod
    def remove_by_id(
        path: Union[str, Path],
        id_value: Any,
        id_field: str = "id"
    ) -> bool:
        """Remove item by ID from JSON array"""
        path = Path(path)
        data = JSONHandler.load(path, default=[])
        
        if not isinstance(data, list):
            return False
        
        original_length = len(data)
        data = [item for item in data if not (isinstance(item, dict) and item.get(id_field) == id_value)]
        
        if len(data) < original_length:
            JSONHandler.save(path, data)
            return True
        
        return False
    
    @staticmethod
    def backup(path: Union[str, Path]) -> Path:
        """Create backup of JSON file"""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Cannot backup: {path} not found")
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = path.with_suffix(f".{timestamp}.backup.json")
        
        shutil.copy2(path, backup_path)
        logger.info(f"Created backup: {backup_path}")
        return backup_path


class VideoFileHandler:
    """Handler for video file operations"""
    
    SUPPORTED_FORMATS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
    
    @staticmethod
    def is_valid_video(path: Union[str, Path]) -> bool:
        """Check if file is a valid video"""
        path = Path(path)
        return path.exists() and path.suffix.lower() in VideoFileHandler.SUPPORTED_FORMATS
    
    @staticmethod
    def get_video_info(path: Union[str, Path]) -> Dict[str, Any]:
        """Get video file information"""
        path = Path(path)
        
        if not path.exists():
            return {}
        
        return {
            "path": str(path),
            "name": path.name,
            "extension": path.suffix.lower(),
            "size_mb": FileHandler.get_file_size_mb(path),
            "created": datetime.fromtimestamp(path.stat().st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat()
        }
    
    @staticmethod
    def list_videos(
        directory: Union[str, Path],
        recursive: bool = False
    ) -> List[Dict[str, Any]]:
        """List all videos in directory with info"""
        directory = Path(directory)
        videos = []
        
        for ext in VideoFileHandler.SUPPORTED_FORMATS:
            pattern = f"*{ext}"
            files = FileHandler.list_files(directory, pattern, recursive)
            videos.extend([VideoFileHandler.get_video_info(f) for f in files])
        
        return sorted(videos, key=lambda x: x.get("modified", ""), reverse=True)
    
    @staticmethod
    def generate_output_path(
        input_path: Union[str, Path],
        output_dir: Union[str, Path],
        suffix: str = "_processed",
        extension: Optional[str] = None
    ) -> Path:
        """Generate output path for processed video"""
        input_path = Path(input_path)
        output_dir = Path(output_dir)
        
        FileHandler.ensure_dir(output_dir)
        
        ext = extension or input_path.suffix
        output_name = f"{input_path.stem}{suffix}{ext}"
        
        return output_dir / output_name
    
    @staticmethod
    def cleanup_temp_files(directory: Union[str, Path], max_age_hours: int = 24):
        """Clean up temporary video files older than max_age_hours"""
        directory = Path(directory)
        if not directory.exists():
            return
        
        now = datetime.now()
        count = 0
        
        for video in VideoFileHandler.list_videos(directory):
            file_path = Path(video["path"])
            modified = datetime.fromisoformat(video["modified"])
            age_hours = (now - modified).total_seconds() / 3600
            
            if age_hours > max_age_hours:
                FileHandler.delete_file(file_path)
                count += 1
        
        if count > 0:
            logger.info(f"Cleaned up {count} temporary video files")


@dataclass
class DataEntry:
    """Base class for data entries with automatic serialization"""
    id: str
    created_at: str
    updated_at: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DataEntry":
        """Create from dictionary"""
        return cls(**data)
    
    def save(self, path: Union[str, Path]):
        """Save entry to JSON file (append to array)"""
        JSONHandler.append(path, self.to_dict())


class DataManager:
    """Manager for handling multiple data files"""
    
    def __init__(self, data_dir: Union[str, Path]):
        self.data_dir = Path(data_dir)
        FileHandler.ensure_dir(self.data_dir)
        
        # Initialize data files
        self.files = {
            "trending": self.data_dir / "trending.json",
            "hashtags": self.data_dir / "hashtags.json",
            "sounds": self.data_dir / "sounds.json",
            "competitors": self.data_dir / "competitors.json"
        }
        
        self._ensure_files_exist()
    
    def _ensure_files_exist(self):
        """Ensure all data files exist"""
        for name, path in self.files.items():
            if not path.exists():
                JSONHandler.save(path, [])
                logger.debug(f"Created empty data file: {path}")
    
    def get(self, data_type: str) -> List[Dict]:
        """Get data by type"""
        if data_type not in self.files:
            raise ValueError(f"Unknown data type: {data_type}")
        return JSONHandler.load(self.files[data_type], default=[])
    
    def save(self, data_type: str, data: List[Dict]) -> Path:
        """Save data by type"""
        if data_type not in self.files:
            raise ValueError(f"Unknown data type: {data_type}")
        return JSONHandler.save(self.files[data_type], data)
    
    def append(self, data_type: str, item: Dict) -> Path:
        """Append item to data file"""
        if data_type not in self.files:
            raise ValueError(f"Unknown data type: {data_type}")
        return JSONHandler.append(self.files[data_type], item)
    
    def clear(self, data_type: str) -> Path:
        """Clear data file"""
        if data_type not in self.files:
            raise ValueError(f"Unknown data type: {data_type}")
        return JSONHandler.save(self.files[data_type], [])
    
    def backup_all(self) -> List[Path]:
        """Backup all data files"""
        backups = []
        for name, path in self.files.items():
            if path.exists():
                backups.append(JSONHandler.backup(path))
        return backups
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics for all data files"""
        stats = {}
        for name, path in self.files.items():
            data = JSONHandler.load(path, default=[])
            stats[name] = {
                "count": len(data) if isinstance(data, list) else 1,
                "size_kb": FileHandler.get_file_size(path) / 1024,
                "last_modified": datetime.fromtimestamp(
                    path.stat().st_mtime
                ).isoformat() if path.exists() else None
            }
        return stats