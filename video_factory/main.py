#!/usr/bin/env python3
"""
Video Factory - Pipeline Orchestrator

Automated pipeline for generating YouTube Shorts about defense technology,
AI, and innovation. Scrapes news via Brave Search, writes scripts with
Ollama (qwen3:14b), and generates video clips with Google Veo 3.1.

Usage:
    python main.py                  # Run full pipeline
    python main.py --scrape-only    # Only scrape and summarize news
    python main.py --script-only    # Generate script from saved summary
    python main.py --video-only     # Generate video from saved script
    python main.py --duration 30    # Set target video duration (30-60s)
    python main.py --topics 5       # Number of search topics to query
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path so modules can import config
sys.path.insert(0, str(Path(__file__).parent))

from config import LOG_OUTPUT_DIR, SCRIPT_OUTPUT_DIR
from scraper.news_scraper import scrape_and_summarize
from scriptgen.script_writer import create_script
from videogen.video_producer import produce_video


def setup_logging() -> None:
    """Configure logging to both console and file."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = LOG_OUTPUT_DIR / f"pipeline_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file),
        ],
    )


def run_scrape(num_topics: int) -> str:
    """Run the news scraping stage."""
    logger = logging.getLogger("pipeline.scrape")
    logger.info("=== Stage 1: Scraping news (%d topics) ===", num_topics)

    summary = scrape_and_summarize(num_topics)
    if not summary:
        logger.error("Scraping produced no results. Check your BRAVE_API_KEY and network connection.")
        return ""

    # Save raw summary for debugging / reuse
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    summary_path = SCRIPT_OUTPUT_DIR / f"{timestamp}_news_summary.json"
    with open(summary_path, "w") as f:
        f.write(summary)
    logger.info("News summary saved to %s", summary_path)

    return summary


def run_script(news_summary: str, target_duration: int) -> dict | None:
    """Run the script generation stage."""
    logger = logging.getLogger("pipeline.script")
    logger.info("=== Stage 2: Generating script (%ds target) ===", target_duration)

    script, filepath = create_script(news_summary, target_duration)
    if script is None:
        logger.error("Script generation failed.")
        return None

    logger.info("Script generated: '%s'", script.get("title", "Untitled"))
    logger.info("Script saved to: %s", filepath)
    return script


def run_video(script: dict) -> list[Path]:
    """Run the video generation stage."""
    logger = logging.getLogger("pipeline.video")
    logger.info("=== Stage 3: Generating video clips ===")

    clips = produce_video(script)
    if not clips:
        logger.error("No video clips were generated.")
        return []

    logger.info("Generated %d clips:", len(clips))
    for clip in clips:
        logger.info("  - %s", clip)

    return clips


def load_latest_file(directory: Path, pattern: str) -> str | None:
    """Load the most recently modified file matching a pattern."""
    files = sorted(directory.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return None
    with open(files[0]) as f:
        return f.read()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Video Factory - Generate YouTube Shorts from defense/tech news"
    )
    parser.add_argument(
        "--scrape-only",
        action="store_true",
        help="Only scrape and summarize news, skip script and video generation",
    )
    parser.add_argument(
        "--script-only",
        action="store_true",
        help="Generate script from the latest saved news summary",
    )
    parser.add_argument(
        "--video-only",
        action="store_true",
        help="Generate video from the latest saved script",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=45,
        choices=range(30, 61),
        metavar="30-60",
        help="Target video duration in seconds (default: 45)",
    )
    parser.add_argument(
        "--topics",
        type=int,
        default=3,
        help="Number of search topics to query (default: 3)",
    )
    return parser.parse_args()


def main() -> None:
    setup_logging()
    logger = logging.getLogger("pipeline")
    args = parse_args()

    logger.info("=" * 60)
    logger.info("VIDEO FACTORY - Pipeline Starting")
    logger.info("=" * 60)

    # --- Scrape-only mode ---
    if args.scrape_only:
        summary = run_scrape(args.topics)
        if summary:
            logger.info("Scrape complete. Use --script-only to generate a script.")
        return

    # --- Script-only mode ---
    if args.script_only:
        summary = load_latest_file(SCRIPT_OUTPUT_DIR, "*_news_summary.json")
        if not summary:
            logger.error("No saved news summary found. Run with --scrape-only first.")
            return
        script = run_script(summary, args.duration)
        if script:
            logger.info("Script complete. Use --video-only to generate video.")
        return

    # --- Video-only mode ---
    if args.video_only:
        script_text = load_latest_file(SCRIPT_OUTPUT_DIR, "*.json")
        if not script_text:
            logger.error("No saved script found. Run with --script-only first.")
            return
        # Skip news summary files
        try:
            script = json.loads(script_text)
        except json.JSONDecodeError:
            logger.error("Failed to parse script file.")
            return
        if "scenes" not in script:
            logger.error("Loaded file is not a script (no 'scenes' key). Run --script-only first.")
            return
        clips = run_video(script)
        if clips:
            logger.info("Video generation complete. %d clips saved.", len(clips))
        return

    # --- Full pipeline ---
    logger.info("Running full pipeline: scrape -> script -> video")

    # Stage 1: Scrape
    summary = run_scrape(args.topics)
    if not summary:
        logger.error("Pipeline aborted: no news data.")
        return

    # Stage 2: Script
    script = run_script(summary, args.duration)
    if script is None:
        logger.error("Pipeline aborted: script generation failed.")
        return

    # Stage 3: Video
    clips = run_video(script)

    # Summary
    logger.info("=" * 60)
    logger.info("PIPELINE COMPLETE")
    logger.info("  Title: %s", script.get("title", "Untitled"))
    logger.info("  Scenes: %d", len(script.get("scenes", [])))
    logger.info("  Clips generated: %d", len(clips))
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
