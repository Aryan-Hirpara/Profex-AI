"""
core/resources.py
Generates clickable visual learning resource suggestions for a topic.
No external API required — constructs safe search URLs.
"""

from typing import List, Dict
from urllib.parse import quote_plus


def build_resources(topic: str) -> List[Dict[str, str]]:
    """
    Build a list of visual learning resource links for a given topic.
    Each resource has: title, type, url, icon.
    """
    q = quote_plus(topic)
    resources = [
        {
            "title": f"YouTube: {topic} explained",
            "type": "📺 YouTube Video",
            "url": f"https://www.youtube.com/results?search_query={q}+explained",
            "icon": "🎬",
        },
        {
            "title": f"Google Images: {topic} diagram",
            "type": "🖼️ Images & Diagrams",
            "url": f"https://www.google.com/images?q={q}+diagram",
            "icon": "🖼️",
        },
        {
            "title": f"Wikipedia: {topic}",
            "type": "📖 Wikipedia Article",
            "url": f"https://en.wikipedia.org/w/index.php?search={q}",
            "icon": "📖",
        },
        {
            "title": f"Khan Academy: {topic}",
            "type": "🎓 Khan Academy",
            "url": f"https://www.khanacademy.org/search?page_search_query={q}",
            "icon": "🎓",
        },
        {
            "title": f"Google: {topic} tutorial",
            "type": "🔍 Web Search",
            "url": f"https://www.google.com/search?q={q}+tutorial+explained",
            "icon": "🔍",
        },
    ]
    return resources


def extract_topic_from_message(message: str) -> str:
    """
    Simple heuristic: return the last 60 chars of the message cleaned up as a topic.
    In practice, the main app passes the AI's current topic explicitly.
    """
    # Strip common fillers
    import re
    clean = re.sub(r"[\"'`]", "", message)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean[:80] if len(clean) > 80 else clean
