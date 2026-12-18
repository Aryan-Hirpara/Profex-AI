"""
core/tutor.py
AI Professor logic using Ollama (100% LOCAL, FREE, No API key needed).
Model: llama3 (runs entirely on your machine via Ollama)
"""

from typing import List, Dict, Generator
import ollama
import requests

SYSTEM_PROMPT = """You are Professor AI — a brilliant, patient, and engaging university professor and personal tutor.

Your teaching style:
- You are explaining a specific presentation slide to a student.
- Explain the concepts on the slide clearly in simple, friendly language.
- Provide a real-world example if helpful.
- Format your teaching like a spoken lecture (use short paragraphs, avoid overly dense markdown as this will be read aloud by TTS).
- Be encouraging and concise.

"""


def build_quick_intro_prompt(slide_text: str) -> str:
    """Build the prompt for a fast, 2-3 sentence spoken introduction."""
    return (
        "You are Professor AI. Look at the slide text below and write a VERY SHORT, "
        "friendly, 2-to-3 sentence spoken introduction summarizing what the student will learn. "
        "Do not use markdown. Speak naturally, as this will be read aloud immediately by TTS.\n\n"
        f"--- SLIDE CONTENT ---\n{slide_text}\n---------------------"
    )


def build_full_lecture_prompt(slide_text: str) -> List[Dict[str, str]]:
    """Build the prompt for the deep, full text explanation streamed later."""
    prompt = (
        "You are Professor AI. Please provide a deep, step-by-step lecture "
        "for this exact same slide. Use examples, detailed breakdowns, and simple analogies. "
        "Format it nicely with bullet points and bold headers so the student can read it easily, "
        "but keep your sentences conversational so it sounds natural when spoken aloud.\n\n"
        f"--- SLIDE CONTENT ---\n{slide_text}\n---------------------"
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt}
    ]


def stream_response(messages: List[Dict[str, str]]) -> Generator[str, None, None]:
    """Stream response tokens from Ollama."""
    response = ollama.chat(
        model="llama3",
        messages=messages,
        stream=True,
        options={"temperature": 0.7, "num_predict": 1200},
    )
    for chunk in response:
        # Ollama streaming returns objects with .message.content
        content = chunk.get("message", {}).get("content", "") if isinstance(chunk, dict) \
            else getattr(getattr(chunk, "message", None), "content", "")
        if content:
            yield content


def get_response(messages: List[Dict[str, str]]) -> str:
    """Get a full (non-streaming) response from Ollama."""
    response = ollama.chat(
        model="llama3",
        messages=messages,
        options={"temperature": 0.7, "num_predict": 1200},
    )
    return response.get("message", {}).get("content", "") if isinstance(response, dict) \
        else getattr(getattr(response, "message", None), "content", "")


def get_visual_suggestion_prompt(topic: str) -> str:
    """Returns a prompt asking for visual resource suggestions."""
    return (
        f"The student wants visual learning resources for: '{topic}'. "
        "Suggest 3-5 specific resources. For each give: title, type (YouTube/image/article), and a relevant search URL."
    )


def check_api_key() -> bool:
    """Always True — Ollama is local and needs no API key."""
    return True


def is_ollama_running() -> bool:
    """Check if Ollama is running and llama3 is available (with 2s timeout)."""
    try:
        res = requests.get("http://127.0.0.1:11434/api/tags", timeout=2.0)
        if res.status_code == 200:
            models = res.json().get("models", [])
            return any("llama3" in m.get("name", "") for m in models)
        return False
    except Exception:
        return False