"""
Video generation module.

Uses Google's Veo 3.1 (via the Gemini API / google-genai SDK) to generate
video clips from scene-by-scene visual prompts, then saves them locally.
"""

import logging
import time
from datetime import datetime
from pathlib import Path

from google import genai
from google.genai import types

from config import (
    GOOGLE_GEMINI_API_KEY,
    VIDEO_ASPECT_RATIO,
    VIDEO_DURATION_SECONDS,
    VIDEO_OUTPUT_DIR,
)

logger = logging.getLogger(__name__)

MODEL_ID = "veo-3.1-generate-preview"
POLL_INTERVAL_SECONDS = 15
MAX_POLL_ATTEMPTS = 60  # 15 minutes max wait per clip


def get_client() -> genai.Client:
    """Create and return a configured Gemini API client."""
    return genai.Client(api_key=GOOGLE_GEMINI_API_KEY)


def generate_clip(
    client: genai.Client,
    visual_prompt: str,
    scene_number: int,
    output_dir: Path,
) -> Path | None:
    """
    Generate a single video clip from a visual prompt using Veo 3.1.

    Args:
        client: Authenticated genai client.
        visual_prompt: Descriptive prompt for the video scene.
        scene_number: Scene number for file naming.
        output_dir: Directory to save the clip.

    Returns:
        Path to the saved video file, or None on failure.
    """
    logger.info("Generating clip for scene %d...", scene_number)
    logger.info("Prompt: %s", visual_prompt[:100])

    try:
        operation = client.models.generate_videos(
            model=MODEL_ID,
            prompt=visual_prompt,
            config=types.GenerateVideosConfig(
                number_of_videos=1,
                duration_seconds=VIDEO_DURATION_SECONDS,
                aspect_ratio=VIDEO_ASPECT_RATIO,
                enhance_prompt=True,
            ),
        )

        # Poll until the operation completes
        attempts = 0
        while not operation.done:
            if attempts >= MAX_POLL_ATTEMPTS:
                logger.error("Timed out waiting for scene %d", scene_number)
                return None
            time.sleep(POLL_INTERVAL_SECONDS)
            operation = client.operations.get(operation)
            attempts += 1
            if attempts % 4 == 0:
                logger.info("Still waiting for scene %d... (%ds elapsed)", scene_number, attempts * POLL_INTERVAL_SECONDS)

        if not operation.response or not operation.response.generated_videos:
            logger.error("No video generated for scene %d", scene_number)
            return None

        # Download and save
        generated_video = operation.response.generated_videos[0]
        client.files.download(file=generated_video.video)

        filename = f"scene_{scene_number:02d}.mp4"
        filepath = output_dir / filename
        generated_video.video.save(str(filepath))

        logger.info("Saved scene %d to %s", scene_number, filepath)
        return filepath

    except Exception as e:
        logger.error("Failed to generate clip for scene %d: %s", scene_number, e)
        return None


def produce_video(script: dict) -> list[Path]:
    """
    Generate all video clips for a script.

    Creates a timestamped subdirectory for the video project and generates
    one clip per scene.

    Args:
        script: Parsed script dict with 'scenes' containing 'visual_prompt'.

    Returns:
        List of paths to successfully generated clips.
    """
    scenes = script.get("scenes", [])
    if not scenes:
        logger.error("Script has no scenes")
        return []

    # Create a project directory for this video
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    title_slug = script.get("title", "untitled").lower()
    title_slug = "".join(c if c.isalnum() or c == " " else "" for c in title_slug)
    title_slug = title_slug.strip().replace(" ", "_")[:50]

    project_dir = VIDEO_OUTPUT_DIR / f"{timestamp}_{title_slug}"
    project_dir.mkdir(parents=True, exist_ok=True)

    logger.info(
        "Starting video production: '%s' (%d scenes) -> %s",
        script.get("title", "Untitled"),
        len(scenes),
        project_dir,
    )

    client = get_client()
    generated_clips = []

    for scene in scenes:
        scene_num = scene.get("scene_number", 0)
        visual_prompt = scene.get("visual_prompt", "")

        if not visual_prompt:
            logger.warning("Scene %d has no visual prompt, skipping", scene_num)
            continue

        clip_path = generate_clip(client, visual_prompt, scene_num, project_dir)
        if clip_path:
            generated_clips.append(clip_path)

    logger.info(
        "Production complete: %d/%d clips generated in %s",
        len(generated_clips),
        len(scenes),
        project_dir,
    )

    return generated_clips
