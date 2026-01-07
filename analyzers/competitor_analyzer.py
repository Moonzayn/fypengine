"""
Competitor Analyzer
Analyzes competitor performance and generates insights
"""

import statistics
from typing import Dict, List, Any, Optional
from collections import Counter, defaultdict
from datetime import datetime

from config.settings import get_settings
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import timestamp_iso, format_number

logger = get_logger(__name__)
settings = get_settings()


class CompetitorAnalyzer:
    """
    Analyzes competitor data and generates strategic insights
    """
    
    def __init__(self):
        self.competitor_data: List[Dict] = []
        self.analysis_results: Dict = {}
    
    def load_data(self):
        """Load competitor data from JSON"""
        logger.info("Loading competitor data...")
        
        self.competitor_data = JSONHandler.load(
            settings.paths.competitors_file,
            default={"data": []}
        ).get("data", [])
        
        logger.info(f"Loaded {len(self.competitor_data)} competitors")
    
    def analyze(self) -> Dict:
        """Perform complete competitor analysis"""
        logger.info("Starting competitor analysis...")
        
        self.load_data()
        
        if not self.competitor_data:
            logger.warning("No competitor data available")
            return {
                "analyzed_at": timestamp_iso(),
                "error": "No competitor data available"
            }
        
        results = {
            "analyzed_at": timestamp_iso(),
            "competitor_count": len(self.competitor_data),
            "performance_summary": self._summarize_performance(),
            "content_analysis": self._analyze_content_patterns(),
            "hashtag_analysis": self._analyze_hashtag_strategies(),
            "posting_patterns": self._analyze_posting_patterns(),
            "benchmarks": self._calculate_benchmarks(),
            "top_performers": self._identify_top_performers(),
            "insights": self._generate_insights(),
            "recommendations": self._generate_recommendations()
        }
        
        self.analysis_results = results
        
        # Save results
        self._save_results()
        
        logger.success("Competitor analysis complete")
        return results
    
    def _summarize_performance(self) -> Dict:
        """Summarize overall competitor performance"""
        if not self.competitor_data:
            return {}
        
        total_followers = sum(c.get("follower_count", 0) for c in self.competitor_data)
        total_videos = sum(c.get("video_count", 0) for c in self.competitor_data)
        
        avg_views = []
        avg_engagement = []
        
        for comp in self.competitor_data:
            if comp.get("avg_views"):
                avg_views.append(comp["avg_views"])
            if comp.get("engagement_rate"):
                avg_engagement.append(comp["engagement_rate"])
        
        summary = {
            "total_followers": total_followers,
            "total_videos": total_videos,
            "avg_followers": total_followers // len(self.competitor_data),
            "avg_views_per_video": int(statistics.mean(avg_views)) if avg_views else 0,
            "avg_engagement_rate": round(statistics.mean(avg_engagement), 2) if avg_engagement else 0,
            "median_followers": int(statistics.median([c.get("follower_count", 0) for c in self.competitor_data])),
            "follower_range": {
                "min": min(c.get("follower_count", 0) for c in self.competitor_data),
                "max": max(c.get("follower_count", 0) for c in self.competitor_data)
            }
        }
        
        return summary
    
    def _analyze_content_patterns(self) -> Dict:
        """Analyze content patterns across competitors"""
        all_themes = []
        theme_performance = defaultdict(lambda: {"count": 0, "total_engagement": 0})
        
        for comp in self.competitor_data:
            themes = comp.get("content_themes", [])
            engagement = comp.get("engagement_rate", 0)
            
            all_themes.extend(themes)
            
            for theme in themes:
                theme_performance[theme]["count"] += 1
                theme_performance[theme]["total_engagement"] += engagement
        
        # Count theme frequency
        theme_counts = Counter(all_themes)
        
        # Calculate average engagement per theme
        theme_rankings = []
        for theme, data in theme_performance.items():
            avg_engagement = data["total_engagement"] / data["count"]
            theme_rankings.append({
                "theme": theme,
                "usage_count": data["count"],
                "avg_engagement": round(avg_engagement, 2),
                "popularity": "high" if data["count"] >= len(self.competitor_data) * 0.5 else "medium"
            })
        
        # Sort by engagement
        theme_rankings.sort(key=lambda x: x["avg_engagement"], reverse=True)
        
        patterns = {
            "most_common_themes": [
                {"theme": theme, "count": count}
                for theme, count in theme_counts.most_common(10)
            ],
            "best_performing_themes": theme_rankings[:10],
            "unique_themes": len(set(all_themes)),
            "avg_themes_per_creator": round(len(all_themes) / len(self.competitor_data), 1)
        }
        
        return patterns
    
    def _analyze_hashtag_strategies(self) -> Dict:
        """Analyze hashtag strategies used by competitors"""
        all_hashtags = []
        hashtag_performance = defaultdict(lambda: {
            "users": set(),
            "total_engagement": 0,
            "count": 0
        })
        
        for comp in self.competitor_data:
            username = comp.get("username", "")
            top_hashtags = comp.get("top_hashtags", [])
            engagement = comp.get("engagement_rate", 0)
            
            all_hashtags.extend(top_hashtags)
            
            for tag in top_hashtags:
                hashtag_performance[tag]["users"].add(username)
                hashtag_performance[tag]["total_engagement"] += engagement
                hashtag_performance[tag]["count"] += 1
        
        # Find most used hashtags
        hashtag_counts = Counter(all_hashtags)
        
        # Calculate hashtag effectiveness
        effective_hashtags = []
        for tag, data in hashtag_performance.items():
            user_count = len(data["users"])
            avg_engagement = data["total_engagement"] / data["count"]
            
            effective_hashtags.append({
                "hashtag": tag,
                "used_by": user_count,
                "avg_engagement": round(avg_engagement, 2),
                "total_usage": data["count"],
                "effectiveness": "high" if avg_engagement > 5 else "medium"
            })
        
        # Sort by effectiveness
        effective_hashtags.sort(key=lambda x: x["avg_engagement"], reverse=True)
        
        analysis = {
            "most_used_hashtags": [
                {"hashtag": tag, "count": count}
                for tag, count in hashtag_counts.most_common(15)
            ],
            "most_effective_hashtags": effective_hashtags[:15],
            "unique_hashtags": len(set(all_hashtags)),
            "avg_hashtags_per_creator": round(
                sum(len(c.get("top_hashtags", [])) for c in self.competitor_data) / len(self.competitor_data),
                1
            )
        }
        
        return analysis
    
    def _analyze_posting_patterns(self) -> Dict:
        """Analyze posting frequency and patterns"""
        frequency_distribution = Counter()
        
        for comp in self.competitor_data:
            frequency = comp.get("posting_frequency", "unknown")
            frequency_distribution[frequency] += 1
        
        patterns = {
            "frequency_distribution": dict(frequency_distribution),
            "most_common_frequency": frequency_distribution.most_common(1)[0][0] if frequency_distribution else "unknown",
            "insights": []
        }
        
        # Generate insights
        if "daily" in frequency_distribution:
            daily_count = frequency_distribution["daily"]
            patterns["insights"].append({
                "finding": f"{daily_count} competitors post daily",
                "implication": "High posting frequency is common among top performers"
            })
        
        return patterns
    
    def _calculate_benchmarks(self) -> Dict:
        """Calculate performance benchmarks"""
        if not self.competitor_data:
            return {}
        
        # Follower benchmarks
        follower_counts = [c.get("follower_count", 0) for c in self.competitor_data]
        
        # View benchmarks
        view_counts = [c.get("avg_views", 0) for c in self.competitor_data if c.get("avg_views")]
        
        # Engagement benchmarks
        engagement_rates = [c.get("engagement_rate", 0) for c in self.competitor_data if c.get("engagement_rate")]
        
        benchmarks = {
            "followers": {
                "min": min(follower_counts) if follower_counts else 0,
                "max": max(follower_counts) if follower_counts else 0,
                "average": int(statistics.mean(follower_counts)) if follower_counts else 0,
                "median": int(statistics.median(follower_counts)) if follower_counts else 0,
                "top_quartile": int(statistics.quantiles(follower_counts, n=4)[-1]) if len(follower_counts) >= 4 else 0
            },
            "avg_views": {
                "min": min(view_counts) if view_counts else 0,
                "max": max(view_counts) if view_counts else 0,
                "average": int(statistics.mean(view_counts)) if view_counts else 0,
                "median": int(statistics.median(view_counts)) if view_counts else 0
            },
            "engagement_rate": {
                "min": round(min(engagement_rates), 2) if engagement_rates else 0,
                "max": round(max(engagement_rates), 2) if engagement_rates else 0,
                "average": round(statistics.mean(engagement_rates), 2) if engagement_rates else 0,
                "median": round(statistics.median(engagement_rates), 2) if engagement_rates else 0,
                "excellent_threshold": round(statistics.quantiles(engagement_rates, n=4)[-1], 2) if len(engagement_rates) >= 4 else 10
            }
        }
        
        return benchmarks
    
    def _identify_top_performers(self) -> Dict:
        """Identify top performing competitors"""
        # By followers
        by_followers = sorted(
            self.competitor_data,
            key=lambda x: x.get("follower_count", 0),
            reverse=True
        )[:5]
        
        # By engagement rate
        by_engagement = sorted(
            [c for c in self.competitor_data if c.get("engagement_rate")],
            key=lambda x: x.get("engagement_rate", 0),
            reverse=True
        )[:5]
        
        # By avg views
        by_views = sorted(
            [c for c in self.competitor_data if c.get("avg_views")],
            key=lambda x: x.get("avg_views", 0),
            reverse=True
        )[:5]
        
        top_performers = {
            "by_followers": [
                {
                    "username": c.get("username"),
                    "followers": c.get("follower_count", 0),
                    "engagement_rate": c.get("engagement_rate", 0)
                }
                for c in by_followers
            ],
            "by_engagement": [
                {
                    "username": c.get("username"),
                    "engagement_rate": c.get("engagement_rate", 0),
                    "followers": c.get("follower_count", 0)
                }
                for c in by_engagement
            ],
            "by_avg_views": [
                {
                    "username": c.get("username"),
                    "avg_views": c.get("avg_views", 0),
                    "followers": c.get("follower_count", 0)
                }
                for c in by_views
            ]
        }
        
        return top_performers
    
    def _generate_insights(self) -> List[Dict]:
        """Generate strategic insights from competitor data"""
        insights = []
        
        # Insight 1: Engagement vs Followers
        benchmarks = self._calculate_benchmarks()
        avg_engagement = benchmarks.get("engagement_rate", {}).get("average", 0)
        
        if avg_engagement > 0:
            insights.append({
                "category": "engagement",
                "insight": f"Average competitor engagement rate is {avg_engagement}%",
                "implication": f"Target {avg_engagement * 1.2:.2f}% to outperform competitors",
                "priority": "high"
            })
        
        # Insight 2: Content themes
        content_analysis = self._analyze_content_patterns()
        top_themes = content_analysis.get("best_performing_themes", [])
        
        if top_themes:
            best_theme = top_themes[0]
            insights.append({
                "category": "content",
                "insight": f"'{best_theme['theme']}' content performs best ({best_theme['avg_engagement']}% engagement)",
                "implication": "Focus on this content type for better performance",
                "priority": "high"
            })
        
        # Insight 3: Hashtag strategy
        hashtag_analysis = self._analyze_hashtag_strategies()
        common_hashtags = hashtag_analysis.get("most_used_hashtags", [])
        
        if common_hashtags:
            insights.append({
                "category": "hashtags",
                "insight": f"Top competitors commonly use: {', '.join(h['hashtag'] for h in common_hashtags[:5])}",
                "implication": "Consider using these hashtags in your content",
                "priority": "medium"
            })
        
        # Insight 4: Posting frequency
        posting_patterns = self._analyze_posting_patterns()
        common_freq = posting_patterns.get("most_common_frequency", "")
        
        if common_freq and common_freq != "unknown":
            insights.append({
                "category": "posting_schedule",
                "insight": f"Most competitors post {common_freq}",
                "implication": "Match or exceed this frequency for algorithm visibility",
                "priority": "high"
            })
        
        return insights
    
    def _generate_recommendations(self) -> List[Dict]:
        """Generate actionable recommendations"""
        recommendations = []
        
        benchmarks = self._calculate_benchmarks()
        
        # Recommendation 1: Engagement target
        target_engagement = benchmarks.get("engagement_rate", {}).get("excellent_threshold", 10)
        
        recommendations.append({
            "priority": "critical",
            "category": "engagement",
            "recommendation": f"Target {target_engagement}%+ engagement rate",
            "reason": "Top quartile competitor performance",
            "action_items": [
                "Create highly engaging hooks",
                "Ask questions to drive comments",
                "Use trending sounds and hashtags",
                "Optimize posting times"
            ]
        })
        
        # Recommendation 2: Content strategy
        content_analysis = self._analyze_content_patterns()
        top_themes = content_analysis.get("best_performing_themes", [])
        
        if top_themes:
            recommendations.append({
                "priority": "high",
                "category": "content_strategy",
                "recommendation": f"Focus on {top_themes[0]['theme']} content",
                "reason": f"Highest engagement among competitors ({top_themes[0]['avg_engagement']}%)",
                "action_items": [
                    f"Create more {top_themes[0]['theme']} videos",
                    "Study top performer content in this category",
                    "Put unique spin on popular themes"
                ]
            })
        
        # Recommendation 3: Hashtag mix
        hashtag_analysis = self._analyze_hashtag_strategies()
        effective_tags = hashtag_analysis.get("most_effective_hashtags", [])
        
        if effective_tags:
            recommendations.append({
                "priority": "medium",
                "category": "hashtags",
                "recommendation": "Use proven competitor hashtags",
                "reason": "These hashtags show high engagement across competitors",
                "action_items": [
                    f"Include: {', '.join(h['hashtag'] for h in effective_tags[:5])}",
                    "Mix with niche-specific tags",
                    "Test and track performance"
                ]
            })
        
        # Recommendation 4: Differentiation
        recommendations.append({
            "priority": "high",
            "category": "differentiation",
            "recommendation": "Find your unique angle",
            "reason": "Stand out in competitive landscape",
            "action_items": [
                "Identify gaps in competitor content",
                "Develop unique personal brand",
                "Focus on underserved sub-niches",
                "Create signature content style"
            ]
        })
        
        return recommendations
    
    def _save_results(self):
        """Save analysis results to file"""
        output_path = settings.paths.analysis_dir / "competitor_analysis.json"
        JSONHandler.save(output_path, self.analysis_results)
        logger.info(f"Saved competitor analysis to {output_path}")
    
    def compare_with_benchmarks(self, your_stats: Dict) -> Dict:
        """Compare your stats with competitor benchmarks"""
        self.load_data()
        benchmarks = self._calculate_benchmarks()
        
        comparison = {
            "your_stats": your_stats,
            "benchmarks": benchmarks,
            "performance": {}
        }
        
        # Compare followers
        your_followers = your_stats.get("followers", 0)
        avg_followers = benchmarks.get("followers", {}).get("average", 0)
        
        if avg_followers > 0:
            follower_ratio = (your_followers / avg_followers) * 100
            comparison["performance"]["followers"] = {
                "vs_average": f"{follower_ratio:.1f}%",
                "status": "above" if follower_ratio > 100 else "below"
            }
        
        # Compare engagement
        your_engagement = your_stats.get("engagement_rate", 0)
        avg_engagement = benchmarks.get("engagement_rate", {}).get("average", 0)
        
        if avg_engagement > 0:
            comparison["performance"]["engagement"] = {
                "vs_average": f"{(your_engagement / avg_engagement * 100):.1f}%",
                "status": "above" if your_engagement > avg_engagement else "below"
            }
        
        return comparison