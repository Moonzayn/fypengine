"""
Niche Analyzer
Analyzes content niche and provides recommendations for niche optimization
"""

import statistics
from typing import Dict, List, Any, Optional, Set
from collections import Counter, defaultdict
import re

from config.settings import get_settings
from config.constants import NICHES, CONTENT_STYLES, EMOTIONAL_TRIGGERS
from utils.file_handler import JSONHandler
from utils.logger import get_logger
from utils.helpers import timestamp_iso, clean_text

logger = get_logger(__name__)
settings = get_settings()


class NicheAnalyzer:
    """
    Analyzes content niche and identifies opportunities
    Provides niche recommendations based on trending data
    """
    
    def __init__(self):
        self.trending_data: List[Dict] = []
        self.hashtag_data: List[Dict] = []
        self.competitor_data: List[Dict] = []
        self.analysis_results: Dict = {}
        self.current_niche = settings.content.default_niche
    
    def load_data(self):
        """Load data from JSON files"""
        logger.info("Loading data for niche analysis...")
        
        self.trending_data = JSONHandler.load(
            settings.paths.trending_file,
            default={"data": []}
        ).get("data", [])
        
        self.hashtag_data = JSONHandler.load(
            settings.paths.hashtags_file,
            default={"data": []}
        ).get("data", [])
        
        self.competitor_data = JSONHandler.load(
            settings.paths.competitors_file,
            default={"data": []}
        ).get("data", [])
        
        logger.info(
            f"Loaded {len(self.trending_data)} trending items, "
            f"{len(self.hashtag_data)} hashtags, "
            f"{len(self.competitor_data)} competitors"
        )
    
    def analyze(self) -> Dict:
        """Perform complete niche analysis"""
        logger.info("Starting niche analysis...")
        
        self.load_data()
        
        results = {
            "analyzed_at": timestamp_iso(),
            "current_niche": self.current_niche,
            "niche_overview": self._analyze_current_niche(),
            "trending_niches": self._identify_trending_niches(),
            "niche_opportunities": self._find_niche_opportunities(),
            "content_gaps": self._identify_content_gaps(),
            "sub_niche_suggestions": self._suggest_sub_niches(),
            "recommendations": self._generate_niche_recommendations()
        }
        
        self.analysis_results = results
        
        # Save results
        self._save_results()
        
        logger.success("Niche analysis complete")
        return results
    
    def _analyze_current_niche(self) -> Dict:
        """Analyze the current configured niche"""
        niche_config = NICHES.get(self.current_niche, NICHES["entertainment"])
        
        analysis = {
            "name": niche_config["name"],
            "keywords": niche_config["keywords"],
            "primary_hashtags": niche_config["hashtags"],
            "target_audience": niche_config["audience"],
            "market_saturation": self._calculate_market_saturation(),
            "competition_level": self._assess_competition_level(),
            "growth_potential": self._assess_growth_potential(),
            "performance_metrics": self._get_niche_performance_metrics()
        }
        
        return analysis
    
    def _calculate_market_saturation(self) -> str:
        """Calculate market saturation for current niche"""
        niche_config = NICHES.get(self.current_niche, {})
        niche_hashtags = set(tag.lower() for tag in niche_config.get("hashtags", []))
        
        # Count how many trending videos use niche hashtags
        matching_videos = 0
        for video in self.trending_data:
            video_hashtags = set(tag.lower() for tag in video.get("hashtags", []))
            if niche_hashtags & video_hashtags:
                matching_videos += 1
        
        total_videos = len(self.trending_data)
        if total_videos == 0:
            return "unknown"
        
        saturation_rate = (matching_videos / total_videos) * 100
        
        if saturation_rate > 50:
            return "high"
        elif saturation_rate > 25:
            return "medium"
        elif saturation_rate > 10:
            return "low"
        else:
            return "very_low"
    
    def _assess_competition_level(self) -> Dict:
        """Assess competition level in current niche"""
        # Count competitors in same niche
        niche_competitors = 0
        total_followers = 0
        
        for comp in self.competitor_data:
            comp_niche = comp.get("niche", "")
            if comp_niche == self.current_niche or not comp_niche:
                niche_competitors += 1
                total_followers += comp.get("follower_count", 0)
        
        avg_followers = total_followers // max(niche_competitors, 1)
        
        competition = {
            "competitor_count": niche_competitors,
            "avg_competitor_followers": avg_followers,
            "level": "unknown"
        }
        
        # Determine level
        if avg_followers > 1_000_000:
            competition["level"] = "very_high"
        elif avg_followers > 100_000:
            competition["level"] = "high"
        elif avg_followers > 10_000:
            competition["level"] = "medium"
        else:
            competition["level"] = "low"
        
        return competition
    
    def _assess_growth_potential(self) -> Dict:
        """Assess growth potential for current niche"""
        niche_config = NICHES.get(self.current_niche, {})
        niche_hashtags = niche_config.get("hashtags", [])
        
        # Analyze hashtag growth
        total_views = 0
        rising_count = 0
        
        for tag in niche_hashtags:
            tag_clean = tag.lstrip("#").lower()
            for hashtag in self.hashtag_data:
                if hashtag.get("name", "").lower() == tag_clean:
                    total_views += hashtag.get("view_count", 0)
                    if hashtag.get("trend_direction") in ["rising", "emerging"]:
                        rising_count += 1
        
        growth = {
            "total_hashtag_views": total_views,
            "rising_hashtags": rising_count,
            "potential": "unknown"
        }
        
        # Determine potential
        if rising_count >= len(niche_hashtags) * 0.5:
            growth["potential"] = "high"
        elif rising_count >= len(niche_hashtags) * 0.3:
            growth["potential"] = "medium"
        else:
            growth["potential"] = "low"
        
        return growth
    
    def _get_niche_performance_metrics(self) -> Dict:
        """Get performance metrics for current niche"""
        niche_config = NICHES.get(self.current_niche, {})
        niche_keywords = set(kw.lower() for kw in niche_config.get("keywords", []))
        
        matching_videos = []
        
        for video in self.trending_data:
            description = video.get("description", "").lower()
            hashtags = [tag.lower() for tag in video.get("hashtags", [])]
            
            # Check if video matches niche
            if any(kw in description for kw in niche_keywords) or \
               any(kw in " ".join(hashtags) for kw in niche_keywords):
                matching_videos.append(video)
        
        if not matching_videos:
            return {
                "avg_views": 0,
                "avg_engagement_rate": 0,
                "avg_virality_score": 0
            }
        
        avg_views = statistics.mean([v.get("views", 0) for v in matching_videos])
        avg_engagement = statistics.mean([v.get("engagement_rate", 0) for v in matching_videos])
        avg_virality = statistics.mean([v.get("virality_score", 0) for v in matching_videos])
        
        return {
            "avg_views": int(avg_views),
            "avg_engagement_rate": round(avg_engagement, 2),
            "avg_virality_score": round(avg_virality, 2),
            "sample_size": len(matching_videos)
        }
    
    def _identify_trending_niches(self) -> List[Dict]:
        """Identify which niches are trending"""
        niche_scores = {}
        
        for niche_key, niche_config in NICHES.items():
            score = 0
            matching_videos = 0
            total_engagement = 0
            
            keywords = set(kw.lower() for kw in niche_config.get("keywords", []))
            hashtags = set(tag.lstrip("#").lower() for tag in niche_config.get("hashtags", []))
            
            # Analyze trending videos
            for video in self.trending_data:
                description = video.get("description", "").lower()
                video_hashtags = set(tag.lstrip("#").lower() for tag in video.get("hashtags", []))
                
                match = False
                
                # Check keywords in description
                if any(kw in description for kw in keywords):
                    match = True
                
                # Check hashtag overlap
                if hashtags & video_hashtags:
                    match = True
                
                if match:
                    matching_videos += 1
                    score += video.get("virality_score", 0)
                    total_engagement += video.get("engagement_rate", 0)
            
            if matching_videos > 0:
                avg_score = score / matching_videos
                avg_engagement = total_engagement / matching_videos
                
                niche_scores[niche_key] = {
                    "niche": niche_config["name"],
                    "key": niche_key,
                    "trend_score": round(avg_score, 1),
                    "avg_engagement": round(avg_engagement, 2),
                    "video_count": matching_videos,
                    "trending": avg_score > 60
                }
        
        # Sort by trend score
        trending = sorted(
            niche_scores.values(),
            key=lambda x: x["trend_score"],
            reverse=True
        )
        
        return trending[:10]
    
    def _find_niche_opportunities(self) -> List[Dict]:
        """Find underserved niche opportunities"""
        opportunities = []
        
        for niche_key, niche_config in NICHES.items():
            # Skip current niche
            if niche_key == self.current_niche:
                continue
            
            hashtags = niche_config.get("hashtags", [])
            
            # Analyze hashtag competition
            low_competition_tags = 0
            total_views = 0
            
            for tag in hashtags:
                tag_clean = tag.lstrip("#").lower()
                for hashtag in self.hashtag_data:
                    if hashtag.get("name", "").lower() == tag_clean:
                        competition = hashtag.get("competition_level", "medium")
                        views = hashtag.get("view_count", 0)
                        
                        if competition in ["low", "very_low"]:
                            low_competition_tags += 1
                        total_views += views
            
            # Count competitors in this niche
            competitor_count = sum(
                1 for c in self.competitor_data
                if c.get("niche") == niche_key
            )
            
            # Calculate opportunity score
            opportunity_score = 0
            
            # Low competition is good
            if low_competition_tags >= len(hashtags) * 0.5:
                opportunity_score += 30
            
            # Decent views is good
            if total_views > 100_000_000:
                opportunity_score += 25
            
            # Few competitors is good
            if competitor_count < 3:
                opportunity_score += 25
            
            # Growth potential
            rising_tags = sum(
                1 for tag in hashtags
                for h in self.hashtag_data
                if h.get("name", "").lower() == tag.lstrip("#").lower()
                and h.get("trend_direction") in ["rising", "emerging"]
            )
            
            if rising_tags > 0:
                opportunity_score += 20
            
            if opportunity_score >= 50:
                opportunities.append({
                    "niche": niche_config["name"],
                    "key": niche_key,
                    "opportunity_score": opportunity_score,
                    "low_competition_tags": low_competition_tags,
                    "competitor_count": competitor_count,
                    "total_views": total_views,
                    "why_opportunity": self._explain_opportunity(
                        low_competition_tags,
                        competitor_count,
                        total_views,
                        rising_tags
                    )
                })
        
        # Sort by opportunity score
        opportunities.sort(key=lambda x: x["opportunity_score"], reverse=True)
        
        return opportunities[:5]
    
    def _explain_opportunity(
        self,
        low_comp_tags: int,
        competitors: int,
        views: int,
        rising: int
    ) -> str:
        """Explain why this is an opportunity"""
        reasons = []
        
        if low_comp_tags > 0:
            reasons.append(f"{low_comp_tags} low-competition hashtags")
        
        if competitors < 5:
            reasons.append("few established competitors")
        
        if views > 1_000_000_000:
            reasons.append("high audience interest")
        
        if rising > 0:
            reasons.append("rising trend")
        
        return ", ".join(reasons) if reasons else "emerging niche"
    
    def _identify_content_gaps(self) -> List[Dict]:
        """Identify content gaps in current niche"""
        gaps = []
        
        # Analyze what content styles are underused
        niche_config = NICHES.get(self.current_niche, {})
        niche_keywords = set(kw.lower() for kw in niche_config.get("keywords", []))
        
        # Count content styles in niche
        style_usage = Counter()
        
        for video in self.trending_data:
            description = video.get("description", "").lower()
            
            # Check if video is in this niche
            if any(kw in description for kw in niche_keywords):
                # Detect content style
                for style in CONTENT_STYLES:
                    if style in description or any(
                        keyword in description
                        for keyword in self._get_style_keywords(style)
                    ):
                        style_usage[style] += 1
        
        # Find underused styles
        total_niche_videos = sum(style_usage.values())
        
        if total_niche_videos > 0:
            for style in CONTENT_STYLES:
                usage = style_usage.get(style, 0)
                usage_rate = (usage / total_niche_videos) * 100
                
                if usage_rate < 10:  # Less than 10% usage
                    gaps.append({
                        "type": "content_style",
                        "gap": style,
                        "current_usage": f"{usage_rate:.1f}%",
                        "opportunity": "high" if usage_rate < 5 else "medium",
                        "suggestion": f"Create {style} content in {niche_config['name']} niche"
                    })
        
        # Analyze emotional triggers
        emotion_usage = Counter()
        
        for video in self.trending_data:
            description = video.get("description", "").lower()
            
            if any(kw in description for kw in niche_keywords):
                for emotion in EMOTIONAL_TRIGGERS:
                    if any(
                        keyword in description
                        for keyword in self._get_emotion_keywords(emotion)
                    ):
                        emotion_usage[emotion] += 1
        
        # Find underused emotions
        for emotion in EMOTIONAL_TRIGGERS:
            usage = emotion_usage.get(emotion, 0)
            if total_niche_videos > 0:
                usage_rate = (usage / total_niche_videos) * 100
                
                if usage_rate < 15:
                    gaps.append({
                        "type": "emotional_trigger",
                        "gap": emotion,
                        "current_usage": f"{usage_rate:.1f}%",
                        "opportunity": "medium",
                        "suggestion": f"Use {emotion} in your content hooks"
                    })
        
        return gaps[:10]
    
    def _get_style_keywords(self, style: str) -> List[str]:
        """Get keywords associated with content style"""
        style_keywords = {
            "educational": ["learn", "how to", "tutorial", "tips", "guide", "explain"],
            "entertaining": ["funny", "lol", "comedy", "hilarious", "entertainment"],
            "inspirational": ["inspire", "motivate", "motivation", "success", "dream"],
            "controversial": ["debate", "unpopular opinion", "hot take", "controversial"],
            "tutorial": ["how to", "step by step", "diy", "make", "create"],
            "storytelling": ["story time", "storytime", "tell you about", "happened"],
            "reaction": ["react", "reacting", "reaction", "responding"],
            "challenge": ["challenge", "trying", "attempt"],
            "behind_the_scenes": ["behind the scenes", "bts", "process", "making"],
            "day_in_life": ["day in", "daily", "routine", "vlog"]
        }
        
        return style_keywords.get(style, [])
    
    def _get_emotion_keywords(self, emotion: str) -> List[str]:
        """Get keywords associated with emotional trigger"""
        emotion_keywords = {
            "curiosity": ["what", "why", "how", "secret", "hidden", "revealed"],
            "surprise": ["shocking", "unexpected", "surprised", "wow", "omg"],
            "humor": ["funny", "lol", "hilarious", "comedy", "joke", "😂"],
            "inspiration": ["inspiring", "motivated", "amazing", "incredible"],
            "nostalgia": ["remember", "throwback", "childhood", "old days"],
            "fear_of_missing_out": ["everyone", "trending", "viral", "you need to"],
            "controversy": ["controversial", "unpopular", "debate", "disagree"],
            "satisfaction": ["satisfying", "oddly satisfying", "perfect"],
            "relatability": ["relatable", "relate", "same", "me too"],
            "shock": ["shocking", "can't believe", "unbelievable", "insane"]
        }
        
        return emotion_keywords.get(emotion, [])
    
    def _suggest_sub_niches(self) -> List[Dict]:
        """Suggest sub-niches within current niche"""
        sub_niches = []
        
        niche_config = NICHES.get(self.current_niche, {})
        
        # Sub-niche suggestions based on main niche
        sub_niche_map = {
            "entertainment": [
                {"name": "Comedy Skits", "focus": "Short comedy scenarios"},
                {"name": "Pranks & Reactions", "focus": "Prank videos with genuine reactions"},
                {"name": "Challenges", "focus": "Trending challenge participation"},
                {"name": "Relatable Content", "focus": "Everyday situations people relate to"}
            ],
            "education": [
                {"name": "Quick Facts", "focus": "Bite-sized educational content"},
                {"name": "Myth Busting", "focus": "Debunking common misconceptions"},
                {"name": "Life Hacks", "focus": "Practical tips and tricks"},
                {"name": "Explainers", "focus": "Simplified complex topics"}
            ],
            "fitness": [
                {"name": "Home Workouts", "focus": "No-equipment exercises"},
                {"name": "Transformation Stories", "focus": "Before/after journeys"},
                {"name": "Nutrition Tips", "focus": "Quick healthy eating advice"},
                {"name": "Exercise Form", "focus": "Proper technique demonstrations"}
            ],
            "beauty": [
                {"name": "Quick Tutorials", "focus": "Fast makeup looks"},
                {"name": "Product Reviews", "focus": "Honest product testing"},
                {"name": "Skincare Routines", "focus": "Morning/night routines"},
                {"name": "Transformations", "focus": "Dramatic before/after"}
            ],
            "food": [
                {"name": "Quick Recipes", "focus": "Under 5-minute recipes"},
                {"name": "Food Hacks", "focus": "Cooking tips and tricks"},
                {"name": "Recipe Recreations", "focus": "Restaurant dish recreations"},
                {"name": "Food Reviews", "focus": "Tasting and rating"}
            ]
        }
        
        suggestions = sub_niche_map.get(self.current_niche, [])
        
        # Add opportunity score to each
        for sub in suggestions:
            # Calculate based on hashtag data
            opportunity = 70  # Base score
            
            sub["opportunity_score"] = opportunity
            sub["primary_niche"] = niche_config["name"]
            sub_niches.append(sub)
        
        return sub_niches
    
    def _generate_niche_recommendations(self) -> List[Dict]:
        """Generate actionable niche recommendations"""
        recommendations = []
        
        # Current niche optimization
        current_analysis = self._analyze_current_niche()
        saturation = current_analysis.get("market_saturation", "unknown")
        
        if saturation == "high":
            recommendations.append({
                "priority": "high",
                "category": "niche_pivot",
                "recommendation": "Consider sub-niche specialization",
                "reason": "Current niche is highly saturated",
                "action_items": [
                    "Review sub-niche suggestions",
                    "Find unique angle within niche",
                    "Differentiate from competitors"
                ]
            })
        
        # Opportunity recommendations
        opportunities = self._find_niche_opportunities()
        if opportunities:
            top_opportunity = opportunities[0]
            recommendations.append({
                "priority": "medium",
                "category": "niche_expansion",
                "recommendation": f"Explore {top_opportunity['niche']} niche",
                "reason": top_opportunity["why_opportunity"],
                "action_items": [
                    f"Test content in {top_opportunity['niche']}",
                    "Use low-competition hashtags",
                    "Analyze audience response"
                ]
            })
        
        # Content gap recommendations
        gaps = self._identify_content_gaps()
        if gaps:
            style_gaps = [g for g in gaps if g["type"] == "content_style"]
            if style_gaps:
                gap = style_gaps[0]
                recommendations.append({
                    "priority": "medium",
                    "category": "content_diversification",
                    "recommendation": gap["suggestion"],
                    "reason": f"Only {gap['current_usage']} of niche uses this style",
                    "action_items": [
                        f"Create {gap['gap']} content",
                        "Test audience reception",
                        "Monitor engagement changes"
                    ]
                })
        
        # General best practices
        recommendations.append({
            "priority": "high",
            "category": "niche_consistency",
            "recommendation": "Maintain niche consistency",
            "reason": "Algorithm rewards consistent content themes",
            "action_items": [
                "80% content in primary niche",
                "20% experimental content",
                "Use niche-specific hashtags consistently"
            ]
        })
        
        return recommendations
    
    def _save_results(self):
        """Save analysis results to file"""
        output_path = settings.paths.analysis_dir / "niche_analysis.json"
        JSONHandler.save(output_path, self.analysis_results)
        logger.info(f"Saved niche analysis to {output_path}")
    
    def recommend_niche_for_content(self, content_description: str) -> Dict:
        """Recommend best niche for a content idea"""
        content_lower = content_description.lower()
        
        niche_matches = {}
        
        for niche_key, niche_config in NICHES.items():
            score = 0
            
            # Check keyword matches
            for keyword in niche_config.get("keywords", []):
                if keyword.lower() in content_lower:
                    score += 10
            
            # Check hashtag relevance
            for hashtag in niche_config.get("hashtags", []):
                tag_clean = hashtag.lstrip("#").lower()
                if tag_clean in content_lower:
                    score += 5
            
            if score > 0:
                niche_matches[niche_key] = {
                    "niche": niche_config["name"],
                    "score": score,
                    "suggested_hashtags": niche_config["hashtags"][:5]
                }
        
        if not niche_matches:
            return {
                "recommended_niche": "general",
                "confidence": "low",
                "suggestion": "Content doesn't strongly match any niche"
            }
        
        # Get best match
        best_match = max(niche_matches.items(), key=lambda x: x[1]["score"])
        
        return {
            "recommended_niche": best_match[1]["niche"],
            "niche_key": best_match[0],
            "confidence": "high" if best_match[1]["score"] >= 20 else "medium",
            "match_score": best_match[1]["score"],
            "suggested_hashtags": best_match[1]["suggested_hashtags"]
        }