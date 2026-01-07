"""
Timing Analyzer
Analyzes best posting times based on engagement patterns and audience activity
"""

import statistics
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import re

from config.settings import get_settings
from config.constants import OPTIMAL_POSTING_TIMES, TIMEZONE_ADJUSTMENTS
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import timestamp_iso, parse_timestamp

logger = get_logger(__name__)
settings = get_settings()


class TimingAnalyzer:
    """
    Analyzes optimal posting times
    Based on competitor activity and engagement patterns
    """
    
    def __init__(self):
        self.competitor_data: List[Dict] = []
        self.trending_data: List[Dict] = []
        self.analysis_results: Dict = {}
    
    def load_data(self):
        """Load data from JSON files"""
        logger.info("Loading data for timing analysis...")
        
        self.competitor_data = JSONHandler.load(
            settings.paths.competitors_file,
            default={"data": []}
        ).get("data", [])
        
        self.trending_data = JSONHandler.load(
            settings.paths.trending_file,
            default={"data": []}
        ).get("data", [])
        
        logger.info(
            f"Loaded {len(self.competitor_data)} competitors, "
            f"{len(self.trending_data)} trending videos"
        )
    
    def analyze(self) -> Dict:
        """Perform complete timing analysis"""
        logger.info("Starting timing analysis...")
        
        self.load_data()
        
        results = {
            "analyzed_at": timestamp_iso(),
            "optimal_times": self._calculate_optimal_times(),
            "hourly_performance": self._analyze_hourly_performance(),
            "daily_patterns": self._analyze_daily_patterns(),
            "competitor_timing": self._analyze_competitor_timing(),
            "recommendations": self._generate_timing_recommendations()
        }
        
        self.analysis_results = results
        
        # Save results
        self._save_results()
        
        logger.success("Timing analysis complete")
        return results
    
    def _calculate_optimal_times(self) -> Dict:
        """Calculate optimal posting times"""
        optimal = {
            "weekday": self._get_default_weekday_times(),
            "weekend": self._get_default_weekend_times(),
            "overall_best": [],
            "by_goal": {}
        }
        
        # Analyze competitor posting times if available
        if self.competitor_data:
            competitor_times = self._extract_posting_times()
            if competitor_times:
                optimal["competitor_patterns"] = competitor_times
        
        # Generate overall best times
        optimal["overall_best"] = [
            {
                "time": "19:00-21:00",
                "day": "Monday-Friday",
                "score": 95,
                "reason": "Peak evening engagement"
            },
            {
                "time": "12:00-14:00",
                "day": "Monday-Friday",
                "score": 85,
                "reason": "Lunch break browsing"
            },
            {
                "time": "14:00-17:00",
                "day": "Saturday-Sunday",
                "score": 90,
                "reason": "Weekend afternoon activity"
            },
            {
                "time": "07:00-09:00",
                "day": "Monday-Friday",
                "score": 75,
                "reason": "Morning commute"
            }
        ]
        
        # By goal
        optimal["by_goal"] = {
            "maximum_reach": {
                "best_time": "19:00-21:00",
                "days": ["Tuesday", "Wednesday", "Thursday"],
                "why": "Highest user activity period"
            },
            "engagement": {
                "best_time": "12:00-14:00",
                "days": ["Monday", "Tuesday", "Wednesday"],
                "why": "Users are more interactive during lunch"
            },
            "going_viral": {
                "best_time": "18:00-20:00",
                "days": ["Wednesday", "Thursday"],
                "why": "Mid-week peak + high share potential"
            }
        }
        
        return optimal
    
    def _get_default_weekday_times(self) -> List[Dict]:
        """Get default weekday posting times"""
        times = []
        
        for slot, data in OPTIMAL_POSTING_TIMES["weekday"].items():
            times.append({
                "slot": slot,
                "time_range": f"{data['start']}-{data['end']}",
                "score": data["score"],
                "priority": "high" if data["score"] >= 90 else "medium"
            })
        
        return sorted(times, key=lambda x: x["score"], reverse=True)
    
    def _get_default_weekend_times(self) -> List[Dict]:
        """Get default weekend posting times"""
        times = []
        
        for slot, data in OPTIMAL_POSTING_TIMES["weekend"].items():
            times.append({
                "slot": slot,
                "time_range": f"{data['start']}-{data['end']}",
                "score": data["score"],
                "priority": "high" if data["score"] >= 90 else "medium"
            })
        
        return sorted(times, key=lambda x: x["score"], reverse=True)
    
    def _analyze_hourly_performance(self) -> Dict:
        """Analyze performance by hour of day"""
        hourly_data = defaultdict(lambda: {
            "post_count": 0,
            "total_views": 0,
            "total_likes": 0,
            "total_engagement": 0
        })
        
        # Analyze trending videos
        for video in self.trending_data:
            posted_at = video.get("posted_at", "")
            if posted_at:
                try:
                    dt = parse_timestamp(posted_at)
                    hour = dt.hour
                    
                    hourly_data[hour]["post_count"] += 1
                    hourly_data[hour]["total_views"] += video.get("views", 0)
                    hourly_data[hour]["total_likes"] += video.get("likes", 0)
                    hourly_data[hour]["total_engagement"] += video.get("engagement_rate", 0)
                except Exception:
                    continue
        
        # Calculate averages
        performance = []
        for hour in range(24):
            data = hourly_data[hour]
            count = data["post_count"]
            
            if count > 0:
                performance.append({
                    "hour": hour,
                    "time_label": f"{hour:02d}:00-{(hour+1)%24:02d}:00",
                    "avg_views": data["total_views"] // count,
                    "avg_likes": data["total_likes"] // count,
                    "avg_engagement": round(data["total_engagement"] / count, 2),
                    "post_count": count,
                    "performance_score": self._calculate_hour_score(data, count)
                })
        
        # Sort by performance score
        performance.sort(key=lambda x: x["performance_score"], reverse=True)
        
        return {
            "hourly_breakdown": performance,
            "best_hours": performance[:5],
            "worst_hours": performance[-5:] if len(performance) >= 5 else []
        }
    
    def _calculate_hour_score(self, data: Dict, count: int) -> float:
        """Calculate performance score for an hour"""
        if count == 0:
            return 0
        
        avg_views = data["total_views"] / count
        avg_engagement = data["total_engagement"] / count
        
        # Normalize and weight
        view_score = min((avg_views / 100000) * 50, 50)
        engagement_score = min(avg_engagement * 5, 50)
        
        return round(view_score + engagement_score, 1)
    
    def _analyze_daily_patterns(self) -> Dict:
        """Analyze performance by day of week"""
        daily_data = defaultdict(lambda: {
            "post_count": 0,
            "total_views": 0,
            "total_engagement": 0
        })
        
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        
        for video in self.trending_data:
            posted_at = video.get("posted_at", "")
            if posted_at:
                try:
                    dt = parse_timestamp(posted_at)
                    day_name = days[dt.weekday()]
                    
                    daily_data[day_name]["post_count"] += 1
                    daily_data[day_name]["total_views"] += video.get("views", 0)
                    daily_data[day_name]["total_engagement"] += video.get("engagement_rate", 0)
                except Exception:
                    continue
        
        # Calculate daily performance
        daily_performance = []
        for day in days:
            data = daily_data[day]
            count = data["post_count"]
            
            if count > 0:
                daily_performance.append({
                    "day": day,
                    "avg_views": data["total_views"] // count,
                    "avg_engagement": round(data["total_engagement"] / count, 2),
                    "post_count": count,
                    "is_weekend": day in ["Saturday", "Sunday"]
                })
        
        return {
            "daily_breakdown": daily_performance,
            "best_day": max(daily_performance, key=lambda x: x["avg_views"]) if daily_performance else None,
            "weekend_vs_weekday": self._compare_weekend_weekday(daily_performance)
        }
    
    def _compare_weekend_weekday(self, daily_performance: List[Dict]) -> Dict:
        """Compare weekend vs weekday performance"""
        weekend = [d for d in daily_performance if d["is_weekend"]]
        weekday = [d for d in daily_performance if not d["is_weekend"]]
        
        weekend_avg = statistics.mean([d["avg_views"] for d in weekend]) if weekend else 0
        weekday_avg = statistics.mean([d["avg_views"] for d in weekday]) if weekday else 0
        
        return {
            "weekend_avg_views": int(weekend_avg),
            "weekday_avg_views": int(weekday_avg),
            "better_performing": "weekend" if weekend_avg > weekday_avg else "weekday",
            "difference_percent": round(abs(weekend_avg - weekday_avg) / max(weekday_avg, 1) * 100, 1)
        }
    
    def _analyze_competitor_timing(self) -> Dict:
        """Analyze when competitors post"""
        timing_patterns = {
            "posting_frequency": {},
            "preferred_times": [],
            "insights": []
        }
        
        if not self.competitor_data:
            return timing_patterns
        
        # Analyze posting frequency
        for comp in self.competitor_data:
            username = comp.get("username", "")
            frequency = comp.get("posting_frequency", "unknown")
            
            if frequency != "unknown":
                timing_patterns["posting_frequency"][username] = frequency
        
        # Find most common posting frequency
        if timing_patterns["posting_frequency"]:
            freq_counts = defaultdict(int)
            for freq in timing_patterns["posting_frequency"].values():
                freq_counts[freq] += 1
            
            most_common = max(freq_counts.items(), key=lambda x: x[1])
            
            timing_patterns["insights"].append({
                "type": "posting_frequency",
                "finding": f"Most competitors post {most_common[0]}",
                "recommendation": f"Consider matching or exceeding this frequency"
            })
        
        return timing_patterns
    
    def _extract_posting_times(self) -> Dict:
        """Extract posting time patterns from competitor data"""
        time_patterns = defaultdict(int)
        
        for comp in self.competitor_data:
            videos = comp.get("recent_videos", [])
            
            for video in videos:
                posted_at = video.get("posted_at", "")
                if posted_at:
                    try:
                        dt = parse_timestamp(posted_at)
                        hour = dt.hour
                        time_slot = self._get_time_slot(hour)
                        time_patterns[time_slot] += 1
                    except Exception:
                        continue
        
        # Convert to list and sort
        patterns = [
            {"time_slot": slot, "frequency": count}
            for slot, count in time_patterns.items()
        ]
        patterns.sort(key=lambda x: x["frequency"], reverse=True)
        
        return {
            "most_common_times": patterns[:5],
            "total_analyzed": sum(p["frequency"] for p in patterns)
        }
    
    def _get_time_slot(self, hour: int) -> str:
        """Convert hour to time slot label"""
        if 6 <= hour < 9:
            return "early_morning"
        elif 9 <= hour < 12:
            return "late_morning"
        elif 12 <= hour < 14:
            return "lunch"
        elif 14 <= hour < 17:
            return "afternoon"
        elif 17 <= hour < 20:
            return "evening"
        elif 20 <= hour < 23:
            return "night"
        else:
            return "late_night"
    
    def _generate_timing_recommendations(self) -> List[Dict]:
        """Generate actionable timing recommendations"""
        recommendations = []
        
        # Peak time recommendation
        recommendations.append({
            "priority": "high",
            "category": "optimal_timing",
            "recommendation": "Post during evening peak hours",
            "specific_times": ["19:00-21:00 on weekdays"],
            "expected_impact": "30-50% higher initial engagement",
            "action_items": [
                "Schedule posts for 7-9 PM local time",
                "Focus on Tuesday-Thursday for best results",
                "Avoid posting after 10 PM"
            ]
        })
        
        # Frequency recommendation
        recommendations.append({
            "priority": "high",
            "category": "posting_frequency",
            "recommendation": "Maintain consistent posting schedule",
            "specific_times": ["1-2 posts per day"],
            "expected_impact": "Algorithm favorability + audience retention",
            "action_items": [
                "Post at least once daily",
                "Space posts 8-12 hours apart if posting twice",
                "Never post more than 3 times in 24 hours"
            ]
        })
        
        # Weekend strategy
        recommendations.append({
            "priority": "medium",
            "category": "weekend_strategy",
            "recommendation": "Optimize weekend posting times",
            "specific_times": ["14:00-17:00 on Sat-Sun"],
            "expected_impact": "20-35% better weekend performance",
            "action_items": [
                "Post in afternoon rather than evening on weekends",
                "Saturday posts tend to perform slightly better than Sunday",
                "Use more entertainment-focused content on weekends"
            ]
        })
        
        # Avoid times
        recommendations.append({
            "priority": "medium",
            "category": "avoid_times",
            "recommendation": "Avoid low-engagement periods",
            "specific_times": ["2:00-6:00 AM", "10:00-11:00 AM weekdays"],
            "expected_impact": "Prevent wasted content",
            "action_items": [
                "Never post between 2-6 AM",
                "Avoid mid-morning weekday slots",
                "Save best content for peak times"
            ]
        })
        
        return recommendations
    
    def _save_results(self):
        """Save analysis results to file"""
        output_path = settings.paths.analysis_dir / "timing_analysis.json"
        JSONHandler.save(output_path, self.analysis_results)
        logger.info(f"Saved timing analysis to {output_path}")
    
    def get_next_optimal_time(
        self,
        from_datetime: Optional[datetime] = None
    ) -> Dict:
        """Get the next optimal posting time"""
        if from_datetime is None:
            from_datetime = datetime.now()
        
        optimal_windows = [
            (7, 9, 70),   # Morning
            (12, 14, 85), # Lunch
            (19, 21, 95), # Evening peak
        ]
        
        # Find next window
        current_hour = from_datetime.hour
        current_day = from_datetime.weekday()
        is_weekend = current_day >= 5
        
        for start, end, score in optimal_windows:
            if current_hour < start:
                # Same day
                target_time = from_datetime.replace(
                    hour=start,
                    minute=0,
                    second=0,
                    microsecond=0
                )
                
                return {
                    "datetime": target_time.isoformat(),
                    "time_label": f"{start:02d}:00-{end:02d}:00",
                    "score": score,
                    "day_type": "weekend" if is_weekend else "weekday",
                    "hours_from_now": (target_time - from_datetime).total_seconds() / 3600
                }
        
        # No more windows today, get first window tomorrow
        tomorrow = from_datetime + timedelta(days=1)
        target_time = tomorrow.replace(hour=7, minute=0, second=0, microsecond=0)
        
        return {
            "datetime": target_time.isoformat(),
            "time_label": "07:00-09:00",
            "score": 70,
            "day_type": "weekend" if tomorrow.weekday() >= 5 else "weekday",
            "hours_from_now": (target_time - from_datetime).total_seconds() / 3600
        }
    
    def generate_weekly_schedule(self, posts_per_week: int = 7) -> List[Dict]:
        """Generate optimal weekly posting schedule"""
        schedule = []
        
        # Best times for each day
        daily_best_times = {
            0: [7, 12, 19],   # Monday
            1: [12, 19],      # Tuesday (best day)
            2: [12, 19],      # Wednesday (best day)
            3: [12, 19],      # Thursday (best day)
            4: [19],          # Friday
            5: [14, 17],      # Saturday
            6: [14],          # Sunday
        }
        
        # Distribute posts across week
        base_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Start from next Monday
        days_until_monday = (7 - base_date.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        next_monday = base_date + timedelta(days=days_until_monday)
        
        post_count = 0
        for day_offset in range(7):
            if post_count >= posts_per_week:
                break
            
            current_day = (next_monday.weekday() + day_offset) % 7
            times = daily_best_times[current_day]
            
            posts_this_day = min(len(times), posts_per_week - post_count)
            
            for i in range(posts_this_day):
                post_time = next_monday + timedelta(days=day_offset, hours=times[i])
                
                schedule.append({
                    "datetime": post_time.isoformat(),
                    "day": post_time.strftime("%A"),
                    "time": f"{times[i]:02d}:00",
                    "score": 95 if times[i] == 19 else 85 if times[i] == 12 else 75,
                    "slot": f"Post {post_count + 1}/{posts_per_week}"
                })
                
                post_count += 1
        
        return schedule