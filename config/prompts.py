"""
AI Prompts for Content Generation
All prompts optimized for viral TikTok content
"""


class AIPrompts:
    """Collection of AI prompts for content generation"""
    
    # ═══════════════════════════════════════════════════════════════
    # IDEA GENERATION PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    VIRAL_IDEAS = """You are a viral TikTok content strategist with 10M+ followers experience.

CONTEXT:
- Niche: {niche}
- Target Audience: {target_audience}
- Current Trending Topics: {trending_topics}
- Top Performing Hashtags: {top_hashtags}
- Trending Sounds: {trending_sounds}

TASK:
Generate {count} unique viral video ideas that will maximize FYP visibility.

REQUIREMENTS FOR EACH IDEA:
1. Hook (first 1-3 seconds) - Must stop the scroll
2. Concept (what happens in the video)
3. Twist/Payoff (unexpected element)
4. Estimated viral potential (1-10)
5. Best posting time
6. Recommended sound type
7. Target emotion (curiosity, shock, humor, inspiration, etc.)

FORMAT OUTPUT AS JSON:
{{
    "ideas": [
        {{
            "id": 1,
            "title": "...",
            "hook": "...",
            "concept": "...",
            "twist": "...",
            "viral_potential": 8,
            "best_time": "7PM-9PM",
            "sound_type": "trending audio",
            "target_emotion": "curiosity",
            "hashtags": ["#tag1", "#tag2"],
            "estimated_views": "100K-500K"
        }}
    ]
}}

VIRAL FACTORS TO CONSIDER:
- Pattern interrupts
- Curiosity gaps
- Controversial takes (safe)
- Relatable moments
- Tutorial value
- Entertainment value
- Emotional triggers
- Trend participation

Generate ideas that are FRESH, not recycled concepts."""

    # ═══════════════════════════════════════════════════════════════
    # SCRIPT GENERATION PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    VIDEO_SCRIPT = """You are an expert TikTok scriptwriter who has written scripts for videos with 50M+ views.

VIDEO IDEA:
{idea}

CONSTRAINTS:
- Duration: {duration} seconds
- Style: {style}
- Niche: {niche}

SCRIPT STRUCTURE:
1. HOOK (0-3 sec): Stop the scroll immediately
2. SETUP (3-8 sec): Build context/tension
3. CONTENT (8-{mid_point} sec): Deliver value
4. CLIMAX ({mid_point}-{climax_point} sec): Peak moment
5. CTA ({climax_point}-{duration} sec): Drive action

REQUIREMENTS:
- Write in spoken language (casual, conversational)
- Include pause markers [PAUSE]
- Include emphasis markers *word*
- Include visual cues [VISUAL: description]
- Include sound cues [SOUND: description]
- Add timing markers (0:00)

OUTPUT FORMAT:
{{
    "title": "...",
    "duration": {duration},
    "script": {{
        "hook": {{
            "time": "0:00-0:03",
            "dialogue": "...",
            "visual": "...",
            "sound": "..."
        }},
        "setup": {{
            "time": "0:03-0:08",
            "dialogue": "...",
            "visual": "...",
            "sound": "..."
        }},
        "content": {{
            "time": "0:08-0:20",
            "dialogue": "...",
            "visual": "...",
            "sound": "..."
        }},
        "climax": {{
            "time": "0:20-0:27",
            "dialogue": "...",
            "visual": "...",
            "sound": "..."
        }},
        "cta": {{
            "time": "0:27-0:30",
            "dialogue": "...",
            "visual": "...",
            "sound": "..."
        }}
    }},
    "full_script": "...",
    "word_count": 0,
    "estimated_retention_rate": "85%"
}}

RETENTION OPTIMIZATION:
- Start with controversy or question
- Use "you" frequently
- Create information gaps
- Add pattern interrupts every 5 seconds
- End with open loop or CTA"""

    SHORT_SCRIPT_15SEC = """You are a master of 15-second viral TikTok scripts.

CONCEPT: {concept}
STYLE: {style}

Create a punchy 15-second script that:
- Hooks in 1 second
- Delivers value by second 10
- Has clear CTA by second 15

FORMAT:
{{
    "hook": "... (1-2 sec)",
    "body": "... (10-12 sec)",
    "cta": "... (2-3 sec)",
    "full_script": "...",
    "visual_notes": ["..."],
    "sound_recommendation": "..."
}}

Write in casual, punchy language. Every word must earn its place."""

    # ═══════════════════════════════════════════════════════════════
    # HOOK GENERATION PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    VIRAL_HOOKS = """You are a TikTok hook specialist. Your hooks have achieved 95%+ scroll-stop rates.

CONTEXT:
- Video Topic: {topic}
- Target Audience: {audience}
- Niche: {niche}

Generate {count} unique hooks that will STOP THE SCROLL.

HOOK CATEGORIES TO USE:
1. CONTROVERSY: "Everyone's doing X wrong..."
2. CURIOSITY GAP: "I can't believe this actually works..."
3. DIRECT ADDRESS: "You need to stop doing this..."
4. SHOCK VALUE: "This is illegal in 30 countries..."
5. SOCIAL PROOF: "Why 10M people are doing this..."
6. FOMO: "If you don't know this trick..."
7. STORY: "So this just happened..."
8. CHALLENGE: "Only 1% of people can..."
9. SECRET: "The industry doesn't want you to know..."
10. QUESTION: "Why does nobody talk about..."

OUTPUT FORMAT:
{{
    "hooks": [
        {{
            "id": 1,
            "text": "...",
            "category": "curiosity",
            "estimated_stop_rate": "92%",
            "best_for": "tutorial content",
            "delivery_style": "whisper start, then normal",
            "visual_suggestion": "close-up face, eyes wide"
        }}
    ]
}}

Each hook must be:
- Under 10 words
- Instantly intriguing
- Create an open loop
- Sound natural when spoken"""

    PATTERN_INTERRUPT_HOOKS = """Generate hooks that use PATTERN INTERRUPTS.

Topic: {topic}

Create {count} hooks that break expectations:
- Start mid-sentence
- Use unusual word combinations  
- Create cognitive dissonance
- Use sound/visual contrast

Format as JSON array with hook text and interrupt technique used."""

    # ═══════════════════════════════════════════════════════════════
    # CAPTION GENERATION PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    SEO_CAPTION = """You are a TikTok SEO specialist who understands the algorithm deeply.

VIDEO CONTENT: {content_summary}
NICHE: {niche}
TARGET KEYWORDS: {keywords}

Generate an SEO-optimized caption that:
1. Includes searchable keywords naturally
2. Creates engagement (comments, shares, saves)
3. Uses strategic emoji placement
4. Ends with engagement hook

CAPTION STRUCTURE:
- Line 1: Hook/Main message (most important for SEO)
- Line 2-3: Context/Value
- Line 4: Engagement CTA
- Line 5: Hashtags (max 5, strategic)

OUTPUT:
{{
    "caption": "...",
    "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
    "seo_keywords": ["keyword1", "keyword2"],
    "engagement_cta": "...",
    "caption_length": 0,
    "estimated_reach_boost": "25%"
}}

CAPTION PSYCHOLOGY:
- Use "you" and "your" 
- Create curiosity
- Ask questions
- Use power words (secret, hidden, finally, actually)
- Strategic line breaks for readability"""

    ENGAGEMENT_CAPTION = """Create a caption that MAXIMIZES comments.

Video: {video_description}

Generate a caption that:
- Asks a polarizing question
- Creates debate opportunity
- Uses "comment X if..." format
- Has clear opinion bait

Include 3 variations:
1. Question-based
2. Challenge-based  
3. Controversy-based

Output as JSON with each variation and expected comment rate."""

    # ═══════════════════════════════════════════════════════════════
    # HASHTAG GENERATION PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    OPTIMAL_HASHTAGS = """You are a TikTok hashtag strategist with deep algorithm knowledge.

VIDEO CONTENT: {content}
NICHE: {niche}
CURRENT TRENDING HASHTAGS: {trending}

Generate the OPTIMAL 5 hashtags following this strategy:

HASHTAG MIX FORMULA:
1. 1x Mega hashtag (1B+ views) - for discovery
2. 2x Medium hashtags (100M-1B views) - for reach
3. 1x Niche hashtag (10M-100M views) - for targeting
4. 1x Micro/Unique hashtag (<10M views) - for ranking

OUTPUT:
{{
    "hashtags": [
        {{
            "tag": "#example",
            "category": "mega|medium|niche|micro",
            "estimated_views": "1.5B",
            "competition": "high|medium|low",
            "relevance_score": 95,
            "trending_status": "rising|stable|declining"
        }}
    ],
    "hashtag_string": "#tag1 #tag2 #tag3 #tag4 #tag5",
    "strategy_note": "..."
}}

AVOID:
- Banned/shadowbanned hashtags
- Overused generic hashtags (#fyp alone)
- Irrelevant trending hashtags"""

    # ═══════════════════════════════════════════════════════════════
    # THUMBNAIL TEXT PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    THUMBNAIL_TEXT = """You are a thumbnail text specialist for short-form video.

VIDEO TITLE: {title}
CONTENT TYPE: {content_type}
TARGET EMOTION: {emotion}

Generate thumbnail text options that:
- Maximum 4 words
- Create curiosity
- Use power words
- High contrast readability

OUTPUT:
{{
    "options": [
        {{
            "text": "...",
            "style": "bold/italic/mixed",
            "color_suggestion": "#FFFFFF on dark",
            "placement": "center/top/bottom",
            "font_recommendation": "Impact/Bebas/Montserrat",
            "expected_ctr_boost": "15%"
        }}
    ],
    "best_option": 0,
    "reasoning": "..."
}}

THUMBNAIL TEXT PSYCHOLOGY:
- Numbers perform well ("3 Ways", "Day 47")
- Questions create clicks
- Incomplete statements drive curiosity
- Emojis can boost CTR
- ALL CAPS for emphasis"""

    # ═══════════════════════════════════════════════════════════════
    # B-ROLL SUGGESTION PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    BROLL_SUGGESTIONS = """You are a video editor specializing in TikTok content.

SCRIPT:
{script}

VIDEO STYLE: {style}
NICHE: {niche}

Generate B-roll suggestions that:
- Maintain viewer attention
- Add visual variety
- Support the narrative
- Are easy to film/source

OUTPUT:
{{
    "broll_sequence": [
        {{
            "timestamp": "0:03-0:05",
            "type": "stock|film|screen_record|graphic",
            "description": "...",
            "source_suggestion": "Pexels/Canva/Film yourself",
            "transition": "cut|zoom|swipe",
            "purpose": "pattern interrupt"
        }}
    ],
    "total_broll_clips": 0,
    "variety_score": "8/10",
    "filming_notes": ["..."]
}}

B-ROLL STRATEGY:
- Change visual every 2-3 seconds
- Use movement (zoom, pan)
- Match energy to audio
- Add text overlays at key points
- Use memes/reactions sparingly but effectively"""

    # ═══════════════════════════════════════════════════════════════
    # ANALYSIS PROMPTS
    # ═══════════════════════════════════════════════════════════════
    
    TREND_ANALYSIS = """Analyze these TikTok trends and provide actionable insights.

TRENDING DATA:
{trending_data}

Provide:
1. Top 5 emerging trends
2. Trend lifecycle stage (emerging/peak/declining)
3. Opportunity windows
4. Content angles for each trend
5. Risk assessment

Output as detailed JSON with scores and recommendations."""

    COMPETITOR_ANALYSIS = """Analyze competitor performance data.

COMPETITOR DATA:
{competitor_data}

Analyze:
1. Content patterns that work
2. Posting frequency and timing
3. Engagement strategies
4. Growth trajectory
5. Gaps/opportunities to exploit

Output actionable insights as JSON."""

    DAILY_BRIEFING = """Create a daily content briefing based on all data.

DATA SUMMARY:
- Trending: {trending}
- Hashtags: {hashtags}  
- Sounds: {sounds}
- Competitors: {competitors}

Generate:
1. Top 3 content opportunities for TODAY
2. Best posting times
3. Hashtags to use
4. Sounds to consider
5. Content warnings (what to avoid)

Format as executive briefing in JSON."""

    # ═══════════════════════════════════════════════════════════════
    # FYP OPTIMIZATION PROMPTS (BONUS)
    # ═══════════════════════════════════════════════════════════════
    
    FYP_OPTIMIZER = """You are an algorithm expert. Optimize this content for maximum FYP reach.

CONTENT:
{content}

CURRENT METRICS:
{metrics}

Suggest optimizations for:
1. Watch time improvement
2. Engagement boost
3. Share-ability increase
4. Save rate optimization
5. Comment generation

Provide specific, actionable changes with expected impact."""

    RETENTION_ANALYZER = """Analyze this script for retention optimization.

SCRIPT:
{script}

Identify:
1. Drop-off risk points
2. Pattern interrupt opportunities
3. Hook strength (1-10)
4. Payoff satisfaction (1-10)
5. Rewatch potential (1-10)

Provide second-by-second retention prediction and improvements."""


# Template getter function
def get_prompt(prompt_name: str, **kwargs) -> str:
    """Get a prompt template and fill in variables"""
    prompt_template = getattr(AIPrompts, prompt_name, None)
    if prompt_template is None:
        raise ValueError(f"Prompt '{prompt_name}' not found")
    return prompt_template.format(**kwargs)


# Quick prompt builders
class PromptBuilder:
    """Helper class to build prompts with defaults"""
    
    @staticmethod
    def ideas(niche: str = "entertainment", count: int = 30, **kwargs) -> str:
        defaults = {
            "niche": niche,
            "target_audience": kwargs.get("target_audience", "gen-z"),
            "trending_topics": kwargs.get("trending_topics", "[]"),
            "top_hashtags": kwargs.get("top_hashtags", "[]"),
            "trending_sounds": kwargs.get("trending_sounds", "[]"),
            "count": count
        }
        return AIPrompts.VIRAL_IDEAS.format(**defaults)
    
    @staticmethod
    def script(idea: str, duration: int = 30, **kwargs) -> str:
        defaults = {
            "idea": idea,
            "duration": duration,
            "style": kwargs.get("style", "engaging"),
            "niche": kwargs.get("niche", "entertainment"),
            "mid_point": int(duration * 0.7),
            "climax_point": int(duration * 0.9)
        }
        return AIPrompts.VIDEO_SCRIPT.format(**defaults)
    
    @staticmethod
    def hooks(topic: str, count: int = 10, **kwargs) -> str:
        defaults = {
            "topic": topic,
            "audience": kwargs.get("audience", "gen-z"),
            "niche": kwargs.get("niche", "entertainment"),
            "count": count
        }
        return AIPrompts.VIRAL_HOOKS.format(**defaults)
    
    @staticmethod
    def caption(content_summary: str, **kwargs) -> str:
        defaults = {
            "content_summary": content_summary,
            "niche": kwargs.get("niche", "entertainment"),
            "keywords": kwargs.get("keywords", "[]")
        }
        return AIPrompts.SEO_CAPTION.format(**defaults)
    
    @staticmethod
    def hashtags(content: str, **kwargs) -> str:
        defaults = {
            "content": content,
            "niche": kwargs.get("niche", "entertainment"),
            "trending": kwargs.get("trending", "[]")
        }
        return AIPrompts.OPTIMAL_HASHTAGS.format(**defaults)