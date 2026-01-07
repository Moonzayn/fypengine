# 🚀 TikTok Content Intelligence LITE

> **No-Database Edition** - A complete TikTok content automation system using file-based storage.

## ✨ Features

### 🔍 Real-time TikTok Scraping
- Trending topics & videos
- Trending hashtags with stats
- Trending sounds & music
- Competitor analysis (posts, views, engagement)

### 📊 Data Analysis Engine
- Virality ranking scores
- Niche recommendations
- Best posting time analysis
- Competitor performance summary
- Daily trending briefings

### 💡 AI Content Generation
- 30+ viral content ideas
- Short-form video scripts (15-30 sec)
- High-retention hooks
- SEO-optimized captions
- Optimal hashtags (max 5)
- Thumbnail text suggestions
- B-roll recommendations

### 🎬 Video Repurposing
- Crop to 9:16 vertical format
- Auto-generated subtitles (Whisper)
- Export to IG Reels & YT Shorts
- FFmpeg-powered processing

### 📅 Auto Posting
- JSON-based scheduler
- Multi-platform support (TikTok, IG, YouTube)
- Playwright/PyAutoGUI automation

### 🌐 Dashboard
- View trending data
- Competitor stats
- Generate content with one click
- Real-time updates

## 🛠️ Installation

```bash
# Clone repository
git clone https://github.com/yourusername/tiktok-intelligence-lite.git
cd tiktok-intelligence-lite

# Run setup script
chmod +x setup.sh
./setup.sh

# Configure environment
cp .env.example .env
nano .env  # Add your API keys

# Activate virtual environment
source venv/bin/activate

# Run application
python run.py