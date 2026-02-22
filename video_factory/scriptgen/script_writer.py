"""
Script generator module.

Takes summarized news from the scraper and uses Ollama (qwen3:14b)
to produce a video script with scene-by-scene visual prompts
suitable for Veo 3.1 video generation.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from config import OLLAMA_BASE_URL, OLLAMA_MODEL, SCRIPT_OUTPUT_DIR

import requests

logger = logging.getLogger(__name__)


def query_ollama(prompt: str) -> str:
    """Send a prompt to Ollama and return the response text."""
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    resp = requests.post(url, json=payload, timeout=180)
    resp.raise_for_status()
    return resp.json().get("response", "")


def generate_script(news_summary: str, target_duration: int = 45) -> dict | None:
    """
    Generate a YouTube Shorts video script from a news summary.

    Args:
        news_summary: JSON string of summarized news stories from the scraper.
        target_duration: Target video duration in seconds (30-60).

    Returns:
        Parsed script dict with scenes and visual prompts, or None on failure.
    """
    num_scenes = max(4, target_duration // 8)  # ~8 seconds per Veo clip

    prompt = f"""/no_think
You are a YouTube Shorts scriptwriter specializing in defense technology,
AI, and futuristic innovation content. Your audience loves dramatic,
fast-paced, visually stunning shorts about cutting-edge tech.

Given the following news summary, create a compelling {target_duration}-second
YouTube Short script.

RULES:
- The video has {num_scenes} scenes, each ~8 seconds of video.
- Each scene needs a VISUAL PROMPT for AI video generation (Veo 3.1).
  Visual prompts must be vivid, cinematic, and describe camera movement.
  Do NOT include text overlays or people's faces in visual prompts.
  Focus on technology, devices, environments, data visualizations,
  dramatic lighting, and futuristic aesthetics.
- Include a voiceover/narration script for each scene.
- The narration must fit within the scene duration when read aloud
  (~2.5 words per second).
- Start with a hook that grabs attention in the first 2 seconds.
- End with a call to action (subscribe, comment, etc.).
- Tone: authoritative, exciting, slightly urgent.

Return ONLY valid JSON with this structure:
{{
  "title": "Short punchy title for the video",
  "hook": "Opening hook text (first 2 seconds)",
  "scenes": [
    {{
      "scene_number": 1,
      "duration_seconds": 8,
      "visual_prompt": "Cinematic description for AI video generation...",
      "narration": "What the voiceover says during this scene...",
      "mood": "intense/dramatic/hopeful/urgent"
    }}
  ],
  "total_duration": {target_duration},
  "hashtags": ["#DefenseTech", "#AI", "..."],
  "description": "YouTube video description text"
}}

News summary to work from:
{news_summary}

Return ONLY the JSON, no other text."""

    logger.info("Generating script for %ds video with %d scenes...", target_duration, num_scenes)
    response = query_ollama(prompt)

    try:
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]
        script = json.loads(cleaned)
        logger.info("Script generated: '%s' with %d scenes", script.get("title", "Untitled"), len(script.get("scenes", [])))
        return script
    except json.JSONDecodeError as e:
        logger.error("Failed to parse script JSON: %s", e)
        logger.debug("Raw response: %s", response[:500])
        return None


def save_script(script: dict) -> Path:
    """Save the generated script to a JSON file and return the path."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    title_slug = script.get("title", "untitled").lower()
    title_slug = "".join(c if c.isalnum() or c == " " else "" for c in title_slug)
    title_slug = title_slug.strip().replace(" ", "_")[:50]

    filename = f"{timestamp}_{title_slug}.json"
    filepath = SCRIPT_OUTPUT_DIR / filename

    with open(filepath, "w") as f:
        json.dump(script, f, indent=2)

    logger.info("Script saved to %s", filepath)
    return filepath


def create_script(news_summary: str, target_duration: int = 45) -> tuple[dict | None, Path | None]:
    """
    Full script creation pipeline: generate script and save to disk.

    Returns:
        Tuple of (script_dict, saved_file_path) or (None, None) on failure.
    """
    script = generate_script(news_summary, target_duration)
    if script is None:
        return None, None

    filepath = save_script(script)
    return script, filepath
