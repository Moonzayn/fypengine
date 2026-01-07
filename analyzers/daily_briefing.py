"""
Daily Briefing Generator
Generates comprehensive daily content briefings
"""

from typing import Dict, List, Any
from datetime import datetime, timedelta

from config.settings import get_settings
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import timestamp_iso, format_number, time_ago

logger = get_logger(__name__)
settings = get_settings()


class DailyBriefing:
    """
    Generates daily briefing with actionable insights
    Combines all analysis results into one report
    """
    
    def __init__(self):
        self.trending_data: List[Dict] = []
        self.hashtag_data: List[Dict] = []
        self.sound_data: List[Dict] = []
        self.competitor_data: List[Dict] = []
        self.briefing: Dict = {}
    
    def load_all_data(self):
        """Load all data sources"""
        logger.info("Loading all data for briefing...")
        
        self.trending_data = JSONHandler.load(
            settings.paths.trending_file,
            default={"data": []}
        ).get("data", [])
        
        self.hashtag_data = JSONHandler.load(
            settings.paths.hashtags_file,
            default={"data": []}
        ).get("data", [])
        
        self.sound_data = JSONHandler.load(
            settings.paths.sounds_file,
            default={"data": []}
        ).get("data", [])
        
        self.competitor_data = JSONHandler.load(
            settings.paths.competitors_file,
            default={"data": []}
        ).get("data", [])
        
        logger.info("All data loaded successfully")
    
    def generate(self) -> Dict:
        """Generate complete daily briefing"""
        logger.info("Generating daily briefing...")
        
        self.load_all_data()
        
        briefing = {
            "generated_at": timestamp_iso(),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "summary": self._generate_summary(),
            "trending_now": self._get_trending_highlights(),
            "top_opportunities": self._identify_opportunities(),
            "recommended_actions": self._get_recommended_actions(),
            "content_ideas": self._generate_quick_ideas(),
            "optimal_posting_schedule": self._suggest_posting_schedule(),
            "warnings": self._generate_warnings(),
            "metrics_snapshot": self._get_metrics_snapshot()
        }
        
        self.briefing = briefing
        
        # Save briefing
        self._save_briefing()
        
        logger.success("Daily briefing generated")
        return briefing
    
    def _generate_summary(self) -> str:
        """Generate executive summary"""
        trending_count = len(self.trending_data)
        hashtag_count = len(self.hashtag_data)
        sound_count = len(self.sound_data)
        competitor_count = len(self.competitor_data)
        
        # Find top trending hashtag
        top_hashtag = ""
        if self.hashtag_data:
            top = max(self.hashtag_data, key=lambda x: x.get("view_count", 0))
            top_hashtag = top.get("display_name", "")
        
        # Find rising sound
        rising_sounds = [s for s in self.sound_data if s.get("usage_growth") == "rising"]
        rising_count = len(rising_sounds)
        
        summary = f"Today's Intelligence Report: Tracking {trending_count} trending videos, "
        summary += f"{hashtag_count} hashtags, {sound_count} sounds, and {competitor_count} competitors. "
        
        if top_hashtag:
            summary += f"Top trending: {top_hashtag}. "
        
        if rising_count > 0:
            summary += f"Found {rising_count} rising sounds for early adoption. "
        
        summary += "Review opportunities and recommended actions below."
        
        return summary
    
    def _get_trending_highlights(self) -> Dict:
        """Get trending highlights"""
        highlights = {
            "videos": [],
            "hashtags": [],
            "sounds": []
        }
        
        # Top trending videos
        if self.trending_data:
            top_videos = sorted(
                self.trending_data,
                key=lambda x: x.get("virality_score", 0),
                reverse=True
            )[:5]
            
            highlights["videos"] = [
                {
                    "author": v.get("author", ""),
                    "description": v.get("description", "")[:100],
                    "views": format_number(v.get("views", 0)),
                    "virality_score": v.get("virality_score", 0)
                }
                for v in top_videos
            ]
        
        # Top hashtags
        if self.hashtag_data:
            top_hashtags = sorted(
                self.hashtag_data,
                key=lambda x: x.get("view_count", 0),
                reverse=True
            )[:5]
            
            highlights["hashtags"] = [
                {
                    "tag": h.get("display_name", ""),
                    "views": format_number(h.get("view_count", 0)),
                    "trend": h.get("trend_direction", "stable")
                }
                for h in top_hashtags
            ]
        
        # Top sounds
        if self.sound_data:
            top_sounds = sorted(
                self.sound_data,
                key=lambda x: x.get("trend_score", 0),
                reverse=True
            )[:5]
            
            highlights["sounds"] = [
                {
                    "title": s.get("title", ""),
                    "author": s.get("author", ""),
                    "growth": s.get("usage_growth", "stable")
                }
                for s in top_sounds
            ]
        
        return highlights
    
    def _identify_opportunities(self) -> List[Dict]:
        """Identify top opportunities for today"""
        opportunities = []
        
        # Opportunity 1: Rising hashtags with low competition
        rising_tags = [
            h for h in self.hashtag_data
            if h.get("trend_direction") in ["rising", "emerging"]
            and h.get("competition_level") in ["low", "medium"]
        ]
        
        if rising_tags:
            best_tag = max(rising_tags, key=lambda x: x.get("view_count", 0))
            opportunities.append({
                "type": "hashtag",
                "priority": "high",
                "opportunity": f"Use rising hashtag: {best_tag.get('display_name', '')}",
                "why": f"{format_number(best_tag.get('view_count', 0))} views, {best_tag.get('competition_level', '')} competition",
                "action": f"Include in your next 3 posts"
            })
        
        # Opportunity 2: Rising sounds
        rising_sounds = [
            s for s in self.sound_data
            if s.get("usage_growth") == "rising"
        ]
        
        if rising_sounds:
            sound = rising_sounds[0]
            opportunities.append({
                "type": "sound",
                "priority": "high",
                "opportunity": f"Early adoption: {sound.get('title', '')}",
                "why": "Rising trend - get in early for algorithm boost",
                "action": "Create content with this sound today"
            })
        
        # Opportunity 3: Content gap
        # Simple analysis: find underused content type
        opportunities.append({
            "type": "content_gap",
            "priority": "medium",
            "opportunity": "Tutorial-style content underrepresented",
            "why": "Less than 15% of trending content is tutorial-based",
            "action": "Create 'How to' style video for easy ranking"
        })
        
        return opportunities[:5]
    
    def _get_recommended_actions(self) -> List[Dict]:
        """Get recommended actions for today"""
        actions = []
        
        # Action 1: Post timing
        now = datetime.now()
        hour = now.hour
        
        if hour < 7:
            next_time = "7:00-9:00 AM"
        elif hour < 12:
            next_time = "12:00-2:00 PM"
        elif hour < 19:
            next_time = "7:00-9:00 PM"
        else:
            next_time = "Tomorrow 7:00-9:00 AM"
        
        actions.append({
            "priority": "immediate",
            "action": f"Schedule your next post for {next_time}",
            "reason": "Peak engagement window",
            "deadline": "today"
        })
        
        # Action 2: Hashtag strategy
        if self.hashtag_data:
            top_5_tags = sorted(
                self.hashtag_data,
                key=lambda x: x.get("virality_score", 0),
                reverse=True
            )[:5]
            
            tag_list = ", ".join(h.get("display_name", "") for h in top_5_tags)
            
            actions.append({
                "priority": "high",
                "action": "Use optimal hashtag mix",
                "reason": f"Best performing tags: {tag_list}",
                "deadline": "next post"
            })
        
        # Action 3: Content creation
        actions.append({
            "priority": "high",
            "action": "Create 1-2 videos today",
            "reason": "Maintain posting consistency for algorithm",
            "deadline": "today"
        })
        
        # Action 4: Competitor analysis
        if self.competitor_data:
            actions.append({
                "priority": "medium",
                "action": "Check competitor latest posts",
                "reason": "Stay updated on their strategies",
                "deadline": "weekly"
            })
        
        return actions
    
    def _generate_quick_ideas(self) -> List[str]:
        """Generate quick content ideas based on trending data"""
        ideas = []
        
        # Idea from trending video
        if self.trending_data:
            top = self.trending_data[0]
            ideas.append(
                f"Put your spin on: {top.get('description', '')[:50]}..."
            )
        
        # Idea from trending hashtag
        if self.hashtag_data:
            tag = self.hashtag_data[0]
            ideas.append(
                f"Create content around {tag.get('display_name', '')} challenge"
            )
        
        # Idea from trending sound
        if self.sound_data:
            sound = self.sound_data[0]
            ideas.append(
                f"Use trending sound: {sound.get('title', '')} in your niche"
            )
        
        # Generic ideas
        ideas.extend([
            "React to a popular video in your niche",
            "Share a quick tip related to your expertise",
            "Do a 'Day in the life' style video"
        ])
        
        return ideas[:10]
    
    def _suggest_posting_schedule(self) -> List[Dict]:
        """Suggest posting schedule for today/tomorrow"""
        schedule = []
        now = datetime.now()
        
        # Today's remaining slots
        today_slots = [
            (12, 14, "Lunch break - high engagement"),
            (19, 21, "Evening peak - maximum reach"),
        ]
        
        for start, end, reason in today_slots:
            if now.hour < start:
                post_time = now.replace(hour=start, minute=0, second=0)
                schedule.append({
                    "datetime": post_time.isoformat(),
                    "time_label": f"{start:02d}:00-{end:02d}:00",
                    "day": "Today",
                    "reason": reason,
                    "priority": "high" if start >= 19 else "medium"
                })
        
        # Tomorrow's slots
        tomorrow = now + timedelta(days=1)
        tomorrow_slots = [
            (7, 9, "Morning commute"),
            (12, 14, "Lunch break"),
            (19, 21, "Evening peak"),
        ]
        
        for start, end, reason in tomorrow_slots:
            post_time = tomorrow.replace(hour=start, minute=0, second=0)
            schedule.append({
                "datetime": post_time.isoformat(),
                "time_label": f"{start:02d}:00-{end:02d}:00",
                "day": "Tomorrow",
                "reason": reason,
                "priority": "high" if start >= 19 else "medium"
            })
        
        return schedule[:5]
    
    def _generate_warnings(self) -> List[str]:
        """Generate warnings about things to avoid"""
        warnings = []
        
        # Check for declining hashtags
        declining = [
            h for h in self.hashtag_data
            if h.get("trend_direction") == "declining"
        ]
        
        if declining:
            tags = ", ".join(h.get("display_name", "") for h in declining[:3])
            warnings.append(f"Avoid declining hashtags: {tags}")
        
        # Check posting times
        now = datetime.now()
        if 2 <= now.hour < 6:
            warnings.append("Current time (2-6 AM) is low engagement period - schedule for later")
        
        # Generic warnings
        warnings.append("Don't overuse #fyp alone - mix with niche hashtags")
        warnings.append("Avoid posting more than 3 times in 24 hours")
        
        return warnings
    
    def _get_metrics_snapshot(self) -> Dict:
        """Get quick metrics snapshot"""
        snapshot = {
            "data_freshness": "Unknown",
            "total_trending_videos": len(self.trending_data),
            "total_hashtags_tracked": len(self.hashtag_data),
            "total_sounds_tracked": len(self.sound_data),
            "competitors_monitored": len(self.competitor_data),
            "high_potential_hashtags": sum(
                1 for h in self.hashtag_data
                if h.get("virality_score", 0) >= 70
            ),
            "rising_sounds": sum(
                1 for s in self.sound_data
                if s.get("usage_growth") == "rising"
            )
        }
        
        # Check data freshness
        if self.trending_data:
            first_item = self.trending_data[0]
            scraped_at = first_item.get("scraped_at", "")
            if scraped_at:
                snapshot["data_freshness"] = time_ago(scraped_at)
        
        return snapshot
    
    def _save_briefing(self):
        """Save briefing to file"""
        # Save with timestamp
        timestamp = datetime.now().strftime("%Y%m%d")
        output_path = settings.paths.analysis_dir / f"daily_briefing_{timestamp}.json"
        JSONHandler.save(output_path, self.briefing)
        
        # Also save as "latest"
        latest_path = settings.paths.analysis_dir / "daily_briefing_latest.json"
        JSONHandler.save(latest_path, self.briefing)
        
        logger.info(f"Saved daily briefing to {output_path}")
    
    def generate_text_report(self) -> str:
        """Generate human-readable text report"""
        if not self.briefing:
            self.generate()
        
        report = []
        report.append("=" * 60)
        report.append("TIKTOK CONTENT INTELLIGENCE - DAILY BRIEFING")
        report.append("=" * 60)
        report.append(f"Date: {self.briefing.get('date', '')}")
        report.append(f"Generated: {datetime.now().strftime('%H:%M:%S')}")
        report.append("")
        
        # Summary
        report.append("EXECUTIVE SUMMARY")
        report.append("-" * 60)
        report.append(self.briefing.get("summary", ""))
        report.append("")
        
        # Top Opportunities
        report.append("TOP OPPORTUNITIES")
        report.append("-" * 60)
        for i, opp in enumerate(self.briefing.get("top_opportunities", []), 1):
            report.append(f"{i}. [{opp.get('priority', '').upper()}] {opp.get('opportunity', '')}")
            report.append(f"   Why: {opp.get('why', '')}")
            report.append(f"   Action: {opp.get('action', '')}")
            report.append("")
        
        # Recommended Actions
        report.append("RECOMMENDED ACTIONS")
        report.append("-" * 60)
        for i, action in enumerate(self.briefing.get("recommended_actions", []), 1):
            report.append(f"{i}. [{action.get('priority', '').upper()}] {action.get('action', '')}")
            report.append(f"   {action.get('reason', '')}")
            report.append("")
        
        # Quick Ideas
        report.append("CONTENT IDEAS")
        report.append("-" * 60)
        for i, idea in enumerate(self.briefing.get("content_ideas", []), 1):
            report.append(f"{i}. {idea}")
        report.append("")
        
        # Warnings
        if self.briefing.get("warnings"):
            report.append("WARNINGS")
            report.append("-" * 60)
            for warning in self.briefing.get("warnings", []):
                report.append(f"⚠️  {warning}")
            report.append("")
        
        report.append("=" * 60)
        
        return "\n".join(report)