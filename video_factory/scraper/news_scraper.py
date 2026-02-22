"""
News scraper module.

Uses Brave Search API to find trending defense/tech/AI news,
then uses Ollama (qwen3:14b) to extract and summarize the key stories.
"""

import json
import logging
import random
from datetime import datetime

import requests

from config import (
    BRAVE_API_KEY,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    SEARCH_TOPICS,
)

logger = logging.getLogger(__name__)

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"


def search_brave(query: str, count: int = 10) -> list[dict]:
    """Search Brave for a query and return results."""
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": BRAVE_API_KEY,
    }
    params = {
        "q": query,
        "count": count,
        "freshness": "pw",  # past week
        "text_decorations": False,
        "extra_snippets": True,
    }
    resp = requests.get(BRAVE_SEARCH_URL, headers=headers, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    results = []
    for item in data.get("web", {}).get("results", []):
        result = {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "description": item.get("description", ""),
            "extra_snippets": item.get("extra_snippets", []),
            "age": item.get("age", ""),
        }
        results.append(result)

    return results


def query_ollama(prompt: str) -> str:
    """Send a prompt to Ollama and return the response text."""
    url = f"{OLLAMA_BASE_URL}/api/generate"
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json().get("response", "")


def gather_news(num_topics: int = 3) -> list[dict]:
    """
    Search multiple topics and return raw search results.

    Randomly selects `num_topics` from the configured SEARCH_TOPICS
    to keep content varied across runs.
    """
    selected_topics = random.sample(SEARCH_TOPICS, min(num_topics, len(SEARCH_TOPICS)))
    all_results = []

    for topic in selected_topics:
        logger.info("Searching Brave for: %s", topic)
        try:
            results = search_brave(topic)
            all_results.extend(results)
            logger.info("Found %d results for '%s'", len(results), topic)
        except requests.RequestException as e:
            logger.error("Brave search failed for '%s': %s", topic, e)

    return all_results


def summarize_news(articles: list[dict]) -> str:
    """
    Use Ollama to analyze raw search results and produce a consolidated
    news briefing suitable for video script generation.
    """
    articles_text = ""
    for i, article in enumerate(articles, 1):
        snippets = " ".join(article.get("extra_snippets", []))
        articles_text += (
            f"\n--- Article {i} ---\n"
            f"Title: {article['title']}\n"
            f"Description: {article['description']}\n"
            f"Extra context: {snippets}\n"
            f"Published: {article.get('age', 'unknown')}\n"
        )

    prompt = f"""/no_think
You are a defense technology and AI news analyst. Below are recent search
results about defense technology, AI, and innovation.

Your task:
1. Identify the 3 most compelling and newsworthy stories from these results.
2. For each story, write a concise 2-3 sentence summary focusing on what
   happened, why it matters, and its implications for defense/technology.
3. Rate each story's "viral potential" for a YouTube Shorts audience (1-10).

Return your analysis as valid JSON with this structure:
{{
  "stories": [
    {{
      "headline": "short punchy headline",
      "summary": "2-3 sentence summary",
      "viral_score": 8,
      "keywords": ["keyword1", "keyword2"],
      "source_title": "original article title"
    }}
  ],
  "date": "{datetime.now().strftime('%Y-%m-%d')}"
}}

Articles to analyze:
{articles_text}

Return ONLY the JSON, no other text."""

    logger.info("Sending %d articles to Ollama for summarization...", len(articles))
    response = query_ollama(prompt)

    # Try to extract JSON from the response
    try:
        # Handle case where model wraps JSON in markdown code block
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]
        json.loads(cleaned)  # validate
        return cleaned
    except json.JSONDecodeError:
        logger.warning("Ollama returned non-JSON response, returning raw text")
        return response


def scrape_and_summarize(num_topics: int = 3) -> str:
    """Full pipeline: search news, then summarize with Ollama."""
    articles = gather_news(num_topics)
    if not articles:
        logger.error("No articles found from Brave Search")
        return ""
    return summarize_news(articles)
