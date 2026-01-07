#!/usr/bin/env python3
"""
TikTok Content Intelligence LITE - Main Entry Point
No-Database Edition
"""

import os
import sys
import asyncio
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from rich import box
import typer

# Load environment variables
load_dotenv()

# Initialize console
console = Console()
app = typer.Typer()


def print_banner():
    """Print application banner"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ████████╗██╗██╗  ██╗████████╗ ██████╗ ██╗  ██╗            ║
║   ╚══██╔══╝██║██║ ██╔╝╚══██╔══╝██╔═══██╗██║ ██╔╝            ║
║      ██║   ██║█████╔╝    ██║   ██║   ██║█████╔╝             ║
║      ██║   ██║██╔═██╗    ██║   ██║   ██║██╔═██╗             ║
║      ██║   ██║██║  ██╗   ██║   ╚██████╔╝██║  ██╗            ║
║      ╚═╝   ╚═╝╚═╝  ╚═╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝            ║
║                                                              ║
║          CONTENT INTELLIGENCE LITE                           ║
║          No-Database Edition v1.0.0                          ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold cyan")


def show_menu():
    """Display main menu"""
    table = Table(box=box.ROUNDED, show_header=False, expand=True)
    table.add_column("Option", style="cyan", width=8)
    table.add_column("Description", style="white")
    
    menu_items = [
        ("1", "🔍 Scrape TikTok Data (Trending, Hashtags, Sounds, Competitors)"),
        ("2", "📊 Analyze Data (Virality, Timing, Niche, Briefing)"),
        ("3", "💡 Generate Content Ideas (30 Viral Ideas)"),
        ("4", "📝 Generate Video Scripts"),
        ("5", "🎯 Generate Hooks & Captions"),
        ("6", "🎬 Repurpose Video (Crop, Subtitles, Export)"),
        ("7", "📅 Manage Post Scheduler"),
        ("8", "🚀 Auto Post to Platforms"),
        ("9", "🌐 Start Dashboard Server"),
        ("10", "⚡ Run Full Pipeline"),
        ("0", "❌ Exit"),
    ]
    
    for opt, desc in menu_items:
        table.add_row(f"[{opt}]", desc)
    
    console.print(Panel(table, title="[bold green]Main Menu[/bold green]", border_style="green"))


async def run_scraper():
    """Run all scrapers"""
    from scrapers import TrendingScraper, HashtagScraper, SoundScraper, CompetitorScraper
    
    console.print("\n[bold yellow]🔍 Starting TikTok Scraping...[/bold yellow]\n")
    
    try:
        # Trending
        console.print("[cyan]→ Scraping trending topics...[/cyan]")
        trending_scraper = TrendingScraper()
        await trending_scraper.scrape()
        console.print("[green]✓ Trending data saved to data/trending.json[/green]")
        
        # Hashtags
        console.print("[cyan]→ Scraping trending hashtags...[/cyan]")
        hashtag_scraper = HashtagScraper()
        await hashtag_scraper.scrape()
        console.print("[green]✓ Hashtags data saved to data/hashtags.json[/green]")
        
        # Sounds
        console.print("[cyan]→ Scraping trending sounds...[/cyan]")
        sound_scraper = SoundScraper()
        await sound_scraper.scrape()
        console.print("[green]✓ Sounds data saved to data/sounds.json[/green]")
        
        # Competitors
        console.print("[cyan]→ Scraping competitor data...[/cyan]")
        competitor_scraper = CompetitorScraper()
        await competitor_scraper.scrape()
        console.print("[green]✓ Competitor data saved to data/competitors.json[/green]")
        
        console.print("\n[bold green]✓ All scraping completed![/bold green]\n")
        
    except Exception as e:
        console.print(f"[red]Error during scraping: {e}[/red]")


async def run_analysis():
    """Run all analyzers"""
    from analyzers import (
        ViralityAnalyzer, 
        TimingAnalyzer, 
        NicheAnalyzer, 
        CompetitorAnalyzer,
        DailyBriefing
    )
    
    console.print("\n[bold yellow]📊 Starting Data Analysis...[/bold yellow]\n")
    
    try:
        # Virality
        console.print("[cyan]→ Calculating virality scores...[/cyan]")
        virality = ViralityAnalyzer()
        virality.analyze()
        console.print("[green]✓ Virality analysis complete[/green]")
        
        # Timing
        console.print("[cyan]→ Analyzing best posting times...[/cyan]")
        timing = TimingAnalyzer()
        timing.analyze()
        console.print("[green]✓ Timing analysis complete[/green]")
        
        # Niche
        console.print("[cyan]→ Generating niche recommendations...[/cyan]")
        niche = NicheAnalyzer()
        niche.analyze()
        console.print("[green]✓ Niche analysis complete[/green]")
        
        # Competitor
        console.print("[cyan]→ Summarizing competitor performance...[/cyan]")
        competitor = CompetitorAnalyzer()
        competitor.analyze()
        console.print("[green]✓ Competitor analysis complete[/green]")
        
        # Daily Briefing
        console.print("[cyan]→ Generating daily briefing...[/cyan]")
        briefing = DailyBriefing()
        briefing.generate()
        console.print("[green]✓ Daily briefing saved to output/analysis/[/green]")
        
        console.print("\n[bold green]✓ All analysis completed![/bold green]\n")
        
    except Exception as e:
        console.print(f"[red]Error during analysis: {e}[/red]")


async def generate_ideas():
    """Generate viral content ideas"""
    from generators import IdeaGenerator
    
    console.print("\n[bold yellow]💡 Generating Viral Content Ideas...[/bold yellow]\n")
    
    try:
        generator = IdeaGenerator()
        ideas = await generator.generate(count=30)
        console.print(f"[green]✓ Generated {len(ideas)} viral ideas[/green]")
        console.print("[green]✓ Saved to output/ideas/[/green]\n")
        
    except Exception as e:
        console.print(f"[red]Error generating ideas: {e}[/red]")


async def generate_scripts():
    """Generate video scripts"""
    from generators import ScriptGenerator
    
    console.print("\n[bold yellow]📝 Generating Video Scripts...[/bold yellow]\n")
    
    try:
        generator = ScriptGenerator()
        scripts = await generator.generate()
        console.print(f"[green]✓ Generated {len(scripts)} scripts[/green]")
        console.print("[green]✓ Saved to output/scripts/[/green]\n")
        
    except Exception as e:
        console.print(f"[red]Error generating scripts: {e}[/red]")


async def generate_hooks_captions():
    """Generate hooks and captions"""
    from generators import HookGenerator, CaptionGenerator
    
    console.print("\n[bold yellow]🎯 Generating Hooks & Captions...[/bold yellow]\n")
    
    try:
        # Hooks
        console.print("[cyan]→ Generating high-retention hooks...[/cyan]")
        hook_gen = HookGenerator()
        hooks = await hook_gen.generate()
        console.print(f"[green]✓ Generated {len(hooks)} hooks[/green]")
        
        # Captions
        console.print("[cyan]→ Generating SEO captions...[/cyan]")
        caption_gen = CaptionGenerator()
        captions = await caption_gen.generate()
        console.print(f"[green]✓ Generated {len(captions)} captions[/green]")
        console.print("[green]✓ Saved to output/captions/[/green]\n")
        
    except Exception as e:
        console.print(f"[red]Error generating hooks/captions: {e}[/red]")


async def repurpose_video():
    """Repurpose video for different platforms"""
    from repurpose import VideoProcessor
    
    console.print("\n[bold yellow]🎬 Video Repurposing...[/bold yellow]\n")
    
    video_path = Prompt.ask("Enter video file path")
    
    if not os.path.exists(video_path):
        console.print("[red]File not found![/red]")
        return
    
    try:
        processor = VideoProcessor(video_path)
        
        # Crop to 9:16
        console.print("[cyan]→ Cropping to 9:16 aspect ratio...[/cyan]")
        processor.crop_vertical()
        console.print("[green]✓ Video cropped[/green]")
        
        # Add subtitles
        add_subs = Confirm.ask("Add auto-generated subtitles?", default=True)
        if add_subs:
            console.print("[cyan]→ Generating subtitles with Whisper...[/cyan]")
            processor.add_subtitles()
            console.print("[green]✓ Subtitles added[/green]")
        
        # Export formats
        console.print("[cyan]→ Exporting to platform formats...[/cyan]")
        processor.export_all()
        console.print("[green]✓ Exported to IG Reels, YT Shorts, TikTok formats[/green]")
        console.print("[green]✓ Saved to output/rendered/[/green]\n")
        
    except Exception as e:
        console.print(f"[red]Error processing video: {e}[/red]")


async def manage_scheduler():
    """Manage post scheduler"""
    from scheduler import PostScheduler
    
    console.print("\n[bold yellow]📅 Post Scheduler[/bold yellow]\n")
    
    scheduler = PostScheduler()
    
    table = Table(box=box.SIMPLE)
    table.add_column("Action", style="cyan")
    table.add_row("[1] View scheduled posts")
    table.add_row("[2] Add new scheduled post")
    table.add_row("[3] Remove scheduled post")
    table.add_row("[4] Clear all scheduled posts")
    table.add_row("[0] Back to main menu")
    
    console.print(table)
    
    choice = Prompt.ask("Select action", choices=["0", "1", "2", "3", "4"])
    
    if choice == "1":
        scheduler.list_posts()
    elif choice == "2":
        file_path = Prompt.ask("Video file path")
        datetime_str = Prompt.ask("Schedule datetime (YYYY-MM-DD HH:MM)")
        platform = Prompt.ask("Platform", choices=["tiktok", "instagram", "youtube"])
        scheduler.add_post(file_path, datetime_str, platform)
    elif choice == "3":
        post_id = Prompt.ask("Post ID to remove")
        scheduler.remove_post(post_id)
    elif choice == "4":
        scheduler.clear_all()


async def auto_post():
    """Auto post to platforms"""
    from scheduler import AutoPoster
    
    console.print("\n[bold yellow]🚀 Auto Posting...[/bold yellow]\n")
    
    try:
        poster = AutoPoster()
        await poster.run()
        console.print("[green]✓ Auto posting complete[/green]\n")
    except Exception as e:
        console.print(f"[red]Error during auto posting: {e}[/red]")


async def start_dashboard():
    """Start web dashboard"""
    from api import start_server
    
    console.print("\n[bold yellow]🌐 Starting Dashboard Server...[/bold yellow]\n")
    console.print("[cyan]Dashboard URL: http://localhost:8000[/cyan]")
    console.print("[cyan]API Docs: http://localhost:8000/docs[/cyan]")
    console.print("[dim]Press Ctrl+C to stop[/dim]\n")
    
    await start_server()


async def run_full_pipeline():
    """Run complete pipeline"""
    console.print("\n[bold yellow]⚡ Running Full Pipeline...[/bold yellow]\n")
    
    await run_scraper()
    await run_analysis()
    await generate_ideas()
    await generate_scripts()
    await generate_hooks_captions()
    
    console.print("\n[bold green]═══════════════════════════════════════[/bold green]")
    console.print("[bold green]✓ FULL PIPELINE COMPLETED SUCCESSFULLY![/bold green]")
    console.print("[bold green]═══════════════════════════════════════[/bold green]\n")


async def main():
    """Main application loop"""
    print_banner()
    
    while True:
        show_menu()
        choice = Prompt.ask("\n[bold cyan]Select option[/bold cyan]", 
                           choices=["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"])
        
        if choice == "0":
            console.print("\n[bold red]Goodbye! 👋[/bold red]\n")
            break
        elif choice == "1":
            await run_scraper()
        elif choice == "2":
            await run_analysis()
        elif choice == "3":
            await generate_ideas()
        elif choice == "4":
            await generate_scripts()
        elif choice == "5":
            await generate_hooks_captions()
        elif choice == "6":
            await repurpose_video()
        elif choice == "7":
            await manage_scheduler()
        elif choice == "8":
            await auto_post()
        elif choice == "9":
            await start_dashboard()
        elif choice == "10":
            await run_full_pipeline()
        
        input("\nPress Enter to continue...")


@app.command()
def cli():
    """TikTok Content Intelligence LITE CLI"""
    asyncio.run(main())


if __name__ == "__main__":
    app()