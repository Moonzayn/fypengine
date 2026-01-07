"""
Virality Analyzer
Calculates virality scores and ranks content by viral potential
"""

import statistics
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

from config.settings import get_settings
from config.constants import (
    ENGAGEMENT_WEIGHTS,
    VIRALITY_THRESHOLDS,
    FYP_FACTORS
)
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import (
    timestamp_iso,
    format_number,
    calculate_engagement_rate,
    calculate_virality_score
)

logger = get_logger(__name__)
settings = get_settings()


class ViralityAnalyzer:
    """
    Analyzes content virality potential
    Provides scoring and ranking based on multiple factors
    """
    
    def __init__(self):
        self.trending_data: List[Dict] = []
        self.hashtag_data: List[Dict] = []
        self.sound_data: List[Dict] = []
        self.analysis_results: Dict = {}
    
    def load_data(self):
        """Load data from JSON files"""
        logger.info("Loading data for virality analysis...")
        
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
        
        logger.info(
            f"Loaded {len(self.trending_data)} trending items, "
            f"{len(self.hashtag_data)} hashtags, "
            f"{len(self.sound_data)} sounds"
        )
    
    def analyze(self) -> Dict:
        """Perform complete virality analysis"""
        logger.info("Starting virality analysis...")
        
        self.load_data()
        
        results = {
            "analyzed_at": timestamp_iso(),
            "video_analysis": self._analyze_videos(),
            "hashtag_analysis": self._analyze_hashtags(),
            "sound_analysis": self._analyze_sounds(),
            "viral_patterns": self._identify_viral_patterns(),
            "recommendations": self._generate_recommendations()
        }
        
        self.analysis_results = results
        
        # Save results
        self._save_results()
        
        logger.success("Virality analysis complete")
        return results
    
    def _analyze_videos(self) -> Dict:
        """Analyze trending videos for virality"""
        if not self.trending_data:
            return {}
        
        logger.info("Analyzing video virality...")
        
        # Calculate virality scores for all videos
        scored_videos = []
        for video in self.trending_data:
            score = self._calculate_video_virality(video)
            video["virality_score"] = score
            video["virality_category"] = self._get_virality_category(score)
            scored_videos.append(video)
        
        # Sort by score
        scored_videos.sort(key=lambda x: x.get("virality_score", 0), reverse=True)
        
        # Get statistics
        scores = [v.get("virality_score", 0) for v in scored_videos]
        
        analysis = {
            "total_videos": len(scored_videos),
            "average_score": round(statistics.mean(scores), 2) if scores else 0,
            "median_score": round(statistics.median(scores), 2) if scores else 0,
            "top_viral_videos": scored_videos[:10],
            "viral_distribution": self._get_viral_distribution(scored_videos),
            "high_potential_count": sum(
                1 for v in scored_videos if v.get("virality_score", 0) >= 70
            )
        }
        
        return analysis
    
    def _analyze_hashtags(self) -> Dict:
        """Analyze hashtags for viral potential"""
        if not self.hashtag_data:
            return {}
        
        logger.info("Analyzing hashtag virality...")
        
        scored_hashtags = []
        for hashtag in self.hashtag_data:
            score = self._calculate_hashtag_virality(hashtag)
            hashtag["virality_score"] = score
            hashtag["virality_category"] = self._get_virality_category(score)
            scored_hashtags.append(hashtag)
        
        scored_hashtags.sort(key=lambda x: x.get("virality_score", 0), reverse=True)
        
        analysis = {
            "total_hashtags": len(scored_hashtags),
            "top_viral_hashtags": scored_hashtags[:15],
            "recommended_mix": self._get_optimal_hashtag_mix(scored_hashtags),
            "trending_vs_niche": self._categorize_hashtags_by_competition(
                scored_hashtags
            )
        }
        
        return analysis
    
    def _analyze_sounds(self) -> Dict:
        """Analyze sounds for viral potential"""
        if not self.sound_data:
            return {}
        
        logger.info("Analyzing sound virality...")
        
        scored_sounds = []
        for sound in self.sound_data:
            score = self._calculate_sound_virality(sound)
            sound["virality_score"] = score
            sound["virality_category"] = self._get_virality_category(score)
            scored_sounds.append(sound)
        
        scored_sounds.sort(key=lambda x: x.get("virality_score", 0), reverse=True)
        
        analysis = {
            "total_sounds": len(scored_sounds),
            "top_viral_sounds": scored_sounds[:10],
            "rising_sounds": [
                s for s in scored_sounds
                if s.get("usage_growth") == "rising"
            ][:5],
            "original_vs_popular": self._categorize_sounds(scored_sounds)
        }
        
        return analysis
    
    def _calculate_video_virality(self, video: Dict) -> float:
        """Calculate virality score for a video"""
        score = 0.0
        
        # Factor 1: Engagement rate (0-25 points)
        engagement_rate = video.get("engagement_rate", 0)
        if engagement_rate > 0:
            score += min(engagement_rate * 2.5, 25)
        
        # Factor 2: View velocity (0-25 points)
        views = video.get("views", 0)
        if views > 0:
            # Normalize views (assuming 1M views = max score)
            view_score = min((views / 1_000_000) * 25, 25)
            score += view_score
        
        # Factor 3: Share ratio (0-20 points)
        shares = video.get("shares", 0)
        likes = video.get("likes", 1)  # Avoid division by zero
        if likes > 0:
            share_ratio = (shares / likes) * 100
            score += min(share_ratio * 2, 20)
        
        # Factor 4: Comment ratio (0-15 points)
        comments = video.get("comments", 0)
        if views > 0:
            comment_rate = (comments / views) * 1000
            score += min(comment_rate * 3, 15)
        
        # Factor 5: Save/Collection ratio (0-15 points)
        saves = video.get("saves", 0)
        if views > 0:
            save_rate = (saves / views) * 1000
            score += min(save_rate * 3, 15)
        
        return round(min(score, 100), 1)
    
    def _calculate_hashtag_virality(self, hashtag: Dict) -> float:
        """Calculate virality score for a hashtag"""
        score = 0.0
        
        # Factor 1: View count normalized (0-30 points)
        view_count = hashtag.get("view_count", 0)
        if view_count >= 10_000_000_000:  # 10B+
            score += 30
        elif view_count >= 1_000_000_000:  # 1B+
            score += 25
        elif view_count >= 100_000_000:  # 100M+
            score += 20
        elif view_count >= 10_000_000:  # 10M+
            score += 15
        else:
            score += 10
        
        # Factor 2: Trending status (0-20 points)
        if hashtag.get("is_trending", False):
            score += 20
        
        # Factor 3: Competition level (0-20 points)
        # Lower competition = higher score for ranking potential
        competition = hashtag.get("competition_level", "medium")
        competition_scores = {
            "very_low": 20,
            "low": 18,
            "medium": 15,
            "high": 12,
            "very_high": 10
        }
        score += competition_scores.get(competition, 15)
        
        # Factor 4: Video count (0-15 points)
        video_count = hashtag.get("video_count", 0)
        if video_count > 0:
            # More videos = more active
            video_score = min((video_count / 10000) * 15, 15)
            score += video_score
        
        # Factor 5: Trend direction (0-15 points)
        trend_direction = hashtag.get("trend_direction", "stable")
        direction_scores = {
            "rising": 15,
            "emerging": 13,
            "stable": 10,
            "declining": 5
        }
        score += direction_scores.get(trend_direction, 10)
        
        return round(min(score, 100), 1)
    
    def _calculate_sound_virality(self, sound: Dict) -> float:
        """Calculate virality score for a sound"""
        score = 0.0
        
        # Factor 1: Video count using sound (0-30 points)
        video_count = sound.get("video_count", 0)
        if video_count > 0:
            count_score = min((video_count / 100000) * 30, 30)
            score += count_score
        
        # Factor 2: Trending status (0-25 points)
        if sound.get("is_trending", False):
            score += 25
        
        # Factor 3: Usage growth (0-20 points)
        growth = sound.get("usage_growth", "stable")
        growth_scores = {
            "viral": 20,
            "rising": 18,
            "growing": 15,
            "emerging": 12,
            "stable": 10
        }
        score += growth_scores.get(growth, 10)
        
        # Factor 4: Original vs Popular (0-15 points)
        if sound.get("is_original", False):
            score += 10  # Original sounds can be unique
        else:
            score += 15  # Popular music may have wider appeal
        
        # Factor 5: Trend score (0-10 points)
        trend_score = sound.get("trend_score", 0)
        score += min(trend_score / 10, 10)
        
        return round(min(score, 100), 1)
    
    def _get_virality_category(self, score: float) -> str:
        """Get virality category based on score"""
        for category, threshold in VIRALITY_THRESHOLDS.items():
            if threshold["min_score"] <= score <= threshold["max_score"]:
                return threshold["label"]
        return "Unknown"
    
    def _get_viral_distribution(self, videos: List[Dict]) -> Dict:
        """Get distribution of videos by virality category"""
        distribution = {
            "viral": 0,
            "high": 0,
            "medium": 0,
            "low": 0
        }
        
        for video in videos:
            score = video.get("virality_score", 0)
            if score >= 85:
                distribution["viral"] += 1
            elif score >= 60:
                distribution["high"] += 1
            elif score >= 30:
                distribution["medium"] += 1
            else:
                distribution["low"] += 1
        
        return distribution
    
    def _get_optimal_hashtag_mix(self, hashtags: List[Dict]) -> Dict:
        """Get optimal mix of hashtags for maximum reach"""
        mix = {
            "strategy": "balanced_reach",
            "hashtags": []
        }
        
        # Strategy: 1 mega + 2 medium + 1 niche + 1 micro
        categories = {
            "mega": [],
            "medium": [],
            "niche": [],
            "micro": []
        }
        
        for hashtag in hashtags:
            view_count = hashtag.get("view_count", 0)
            
            if view_count >= 1_000_000_000:
                categories["mega"].append(hashtag)
            elif view_count >= 100_000_000:
                categories["medium"].append(hashtag)
            elif view_count >= 10_000_000:
                categories["niche"].append(hashtag)
            else:
                categories["micro"].append(hashtag)
        
        # Pick optimal mix
        if categories["mega"]:
            mix["hashtags"].append(categories["mega"][0])
        
        if len(categories["medium"]) >= 2:
            mix["hashtags"].extend(categories["medium"][:2])
        
        if categories["niche"]:
            mix["hashtags"].append(categories["niche"][0])
        
        if categories["micro"]:
            mix["hashtags"].append(categories["micro"][0])
        
        # If we don't have 5, fill from remaining
        while len(mix["hashtags"]) < 5:
            for cat in categories.values():
                if cat and len(mix["hashtags"]) < 5:
                    for tag in cat:
                        if tag not in mix["hashtags"]:
                            mix["hashtags"].append(tag)
                            break
            break
        
        return mix
    
    def _categorize_hashtags_by_competition(
        self,
        hashtags: List[Dict]
    ) -> Dict:
        """Categorize hashtags by competition level"""
        categories = {
            "trending_mega": [],
            "high_reach": [],
            "growth_opportunity": [],
            "easy_ranking": []
        }
        
        for hashtag in hashtags:
            view_count = hashtag.get("view_count", 0)
            competition = hashtag.get("competition_level", "medium")
            
            if view_count >= 10_000_000_000:
                categories["trending_mega"].append(hashtag)
            elif view_count >= 100_000_000 and competition in ["medium", "high"]:
                categories["high_reach"].append(hashtag)
            elif view_count >= 10_000_000 and competition in ["low", "medium"]:
                categories["growth_opportunity"].append(hashtag)
            elif competition == "very_low":
                categories["easy_ranking"].append(hashtag)
        
        return {
            k: v[:5] for k, v in categories.items()
        }
    
    def _categorize_sounds(self, sounds: List[Dict]) -> Dict:
        """Categorize sounds by type and popularity"""
        categories = {
            "viral_original": [],
            "viral_popular_music": [],
            "rising_sounds": [],
            "underutilized": []
        }
        
        for sound in sounds:
            is_original = sound.get("is_original", False)
            video_count = sound.get("video_count", 0)
            growth = sound.get("usage_growth", "stable")
            
            if is_original and video_count > 50000:
                categories["viral_original"].append(sound)
            elif not is_original and video_count > 100000:
                categories["viral_popular_music"].append(sound)
            elif growth in ["rising", "growing"]:
                categories["rising_sounds"].append(sound)
            elif video_count < 10000 and growth == "emerging":
                categories["underutilized"].append(sound)
        
        return {
            k: v[:5] for k, v in categories.items()
        }
    
    def _identify_viral_patterns(self) -> Dict:
        """Identify common patterns in viral content"""
        patterns = {
            "common_elements": [],
            "optimal_characteristics": {},
            "success_factors": []
        }
        
        if not self.trending_data:
            return patterns
        
        # Get top 20% viral videos
        top_videos = sorted(
            self.trending_data,
            key=lambda x: x.get("virality_score", 0),
            reverse=True
        )[:max(len(self.trending_data) // 5, 10)]
        
        # Analyze common hashtags
        hashtag_freq = {}
        for video in top_videos:
            for tag in video.get("hashtags", []):
                hashtag_freq[tag] = hashtag_freq.get(tag, 0) + 1
        
        common_hashtags = sorted(
            hashtag_freq.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        patterns["common_elements"].append({
            "type": "hashtags",
            "items": [{"tag": tag, "frequency": freq} for tag, freq in common_hashtags]
        })
        
        # Analyze engagement patterns
        avg_engagement = statistics.mean(
            [v.get("engagement_rate", 0) for v in top_videos if v.get("engagement_rate")]
        ) if top_videos else 0
        
        avg_views = statistics.mean(
            [v.get("views", 0) for v in top_videos]
        ) if top_videos else 0
        
        patterns["optimal_characteristics"] = {
            "avg_engagement_rate": round(avg_engagement, 2),
            "avg_views": int(avg_views),
            "avg_virality_score": round(
                statistics.mean([v.get("virality_score", 0) for v in top_videos]),
                2
            )
        }
        
        # Success factors
        patterns["success_factors"] = [
            {
                "factor": "High Engagement Rate",
                "threshold": f"{avg_engagement}%+",
                "importance": "critical"
            },
            {
                "factor": "Optimal Hashtag Mix",
                "threshold": "5 hashtags (varied competition)",
                "importance": "high"
            },
            {
                "factor": "Trending Sound",
                "threshold": "Rising or viral sound",
                "importance": "high"
            },
            {
                "factor": "Share-worthy Content",
                "threshold": "High share-to-like ratio",
                "importance": "medium"
            }
        ]
        
        return patterns
    
    def _generate_recommendations(self) -> List[Dict]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # Hashtag recommendations
        if self.hashtag_data:
            top_hashtag = max(
                self.hashtag_data,
                key=lambda x: x.get("virality_score", 0),
                default={}
            )
            
            if top_hashtag:
                recommendations.append({
                    "category": "hashtags",
                    "priority": "high",
                    "action": "Use optimal hashtag mix",
                    "details": f"Lead with #{top_hashtag.get('name', '')}, mix with niche tags",
                    "expected_impact": "25-40% reach increase"
                })
        
        # Sound recommendations
        if self.sound_data:
            rising_sounds = [
                s for s in self.sound_data
                if s.get("usage_growth") == "rising"
            ]
            
            if rising_sounds:
                recommendations.append({
                    "category": "sounds",
                    "priority": "high",
                    "action": "Use rising sounds",
                    "details": f"Found {len(rising_sounds)} rising sounds - early adoption advantage",
                    "expected_impact": "15-30% FYP boost"
                })
        
        # Content recommendations
        viral_patterns = self._identify_viral_patterns()
        optimal_engagement = viral_patterns.get("optimal_characteristics", {}).get(
            "avg_engagement_rate", 0
        )
        
        if optimal_engagement > 0:
            recommendations.append({
                "category": "engagement",
                "priority": "critical",
                "action": "Optimize for engagement",
                "details": f"Target {optimal_engagement}%+ engagement rate",
                "expected_impact": "Direct FYP algorithm boost"
            })
        
        # Timing recommendations
        recommendations.append({
            "category": "timing",
            "priority": "medium",
            "action": "Post during peak hours",
            "details": "7-9 PM weekdays, 2-5 PM weekends",
            "expected_impact": "20-35% initial engagement boost"
        })
        
        return recommendations
    
    def _save_results(self):
        """Save analysis results to file"""
        output_path = settings.paths.analysis_dir / "virality_analysis.json"
        JSONHandler.save(output_path, self.analysis_results)
        logger.info(f"Saved virality analysis to {output_path}")
    
    def get_content_score(
        self,
        hashtags: List[str],
        sound_id: Optional[str] = None,
        expected_views: int = 10000
    ) -> Dict:
        """Score a content idea based on hashtags and sound"""
        self.load_data()
        
        score_breakdown = {
            "total_score": 0,
            "hashtag_score": 0,
            "sound_score": 0,
            "potential_category": "unknown",
            "recommendations": []
        }
        
        # Score hashtags
        hashtag_scores = []
        for tag in hashtags:
            tag_clean = tag.lstrip("#").lower()
            for h in self.hashtag_data:
                if h.get("name", "").lower() == tag_clean:
                    hashtag_scores.append(h.get("virality_score", 0))
                    break
        
        if hashtag_scores:
            score_breakdown["hashtag_score"] = round(
                statistics.mean(hashtag_scores),
                1
            )
        
        # Score sound
        if sound_id:
            for s in self.sound_data:
                if s.get("sound_id") == sound_id:
                    score_breakdown["sound_score"] = s.get("virality_score", 0)
                    break
        
        # Calculate total
        total = (
            score_breakdown["hashtag_score"] * 0.6 +
            score_breakdown["sound_score"] * 0.4
        )
        score_breakdown["total_score"] = round(total, 1)
        
        # Categorize
        if total >= 75:
            score_breakdown["potential_category"] = "High Viral Potential"
        elif total >= 50:
            score_breakdown["potential_category"] = "Good Potential"
        elif total >= 25:
            score_breakdown["potential_category"] = "Moderate Potential"
        else:
            score_breakdown["potential_category"] = "Low Potential"
        
        return score_breakdown
    
    def rank_content_ideas(self, ideas: List[Dict]) -> List[Dict]:
        """Rank content ideas by viral potential"""
        self.load_data()
        
        ranked = []
        for idea in ideas:
            hashtags = idea.get("hashtags", [])
            sound = idea.get("sound_id")
            
            score = self.get_content_score(hashtags, sound)
            idea["virality_assessment"] = score
            ranked.append(idea)
        
        # Sort by total score
        ranked.sort(
            key=lambda x: x.get("virality_assessment", {}).get("total_score", 0),
            reverse=True
        )
        
        return ranked