#!/bin/bash

# ============================================
# TikTok Content Intelligence LITE - Setup
# ============================================

set -e

echo "╔════════════════════════════════════════════╗"
echo "║  TikTok Content Intelligence LITE Setup    ║"
echo "║  No-Database Edition                       ║"
echo "╚════════════════════════════════════════════╝"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check Python version
echo -e "${YELLOW}[1/8] Checking Python version...${NC}"
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.10"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" = "$required_version" ]; then
    echo -e "${GREEN}✓ Python $python_version detected${NC}"
else
    echo -e "${RED}✗ Python 3.10+ required. Current: $python_version${NC}"
    exit 1
fi

# Create virtual environment
echo -e "${YELLOW}[2/8] Creating virtual environment...${NC}"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${GREEN}✓ Virtual environment already exists${NC}"
fi

# Activate virtual environment
echo -e "${YELLOW}[3/8] Activating virtual environment...${NC}"
source venv/bin/activate
echo -e "${GREEN}✓ Virtual environment activated${NC}"

# Upgrade pip
echo -e "${YELLOW}[4/8] Upgrading pip...${NC}"
pip install --upgrade pip setuptools wheel
echo -e "${GREEN}✓ Pip upgraded${NC}"

# Install requirements
echo -e "${YELLOW}[5/8] Installing Python dependencies...${NC}"
pip install -r requirements.txt
echo -e "${GREEN}✓ Python dependencies installed${NC}"

# Install Playwright browsers
echo -e "${YELLOW}[6/8] Installing Playwright browsers...${NC}"
playwright install chromium
playwright install-deps
echo -e "${GREEN}✓ Playwright browsers installed${NC}"

# Check FFmpeg
echo -e "${YELLOW}[7/8] Checking FFmpeg installation...${NC}"
if command -v ffmpeg &> /dev/null; then
    ffmpeg_version=$(ffmpeg -version | head -n1)
    echo -e "${GREEN}✓ FFmpeg detected: $ffmpeg_version${NC}"
else
    echo -e "${YELLOW}Installing FFmpeg...${NC}"
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew install ffmpeg
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        sudo apt-get update && sudo apt-get install -y ffmpeg
    else
        echo -e "${RED}Please install FFmpeg manually${NC}"
    fi
fi

# Create folder structure
echo -e "${YELLOW}[8/8] Creating folder structure...${NC}"

# Data folders
mkdir -p data/cache

# Output folders
mkdir -p output/scripts
mkdir -p output/captions
mkdir -p output/thumbnails
mkdir -p output/ideas
mkdir -p output/analysis
mkdir -p output/rendered

# Frontend assets
mkdir -p frontend/css
mkdir -p frontend/js
mkdir -p frontend/assets

# Initialize JSON files
echo '[]' > data/trending.json
echo '[]' > data/hashtags.json
echo '[]' > data/sounds.json
echo '[]' > data/competitors.json
echo '[]' > scheduler/scheduler.json

echo -e "${GREEN}✓ Folder structure created${NC}"

# Create .env file
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "${GREEN}✓ .env file created from template${NC}"
fi

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║  ✓ Setup Complete!                         ║"
echo "╠════════════════════════════════════════════╣"
echo "║  Next steps:                               ║"
echo "║  1. Edit .env with your API keys           ║"
echo "║  2. Run: source venv/bin/activate          ║"
echo "║  3. Run: python run.py                     ║"
echo "╚════════════════════════════════════════════╝"