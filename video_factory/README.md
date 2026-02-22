# Video Factory

Automated pipeline for generating YouTube Shorts about defense technology, AI, and innovation.

## How It Works

1. **Scrape** - Brave Search API finds trending news on defense tech, AI, autonomous systems, etc.
2. **Summarize** - Ollama (qwen3:14b) analyzes the articles and picks the top stories.
3. **Script** - Ollama generates a scene-by-scene video script with visual prompts and narration.
4. **Generate** - Google Veo 3.1 produces video clips from the visual prompts.

## Setup

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.ai) installed locally with `qwen3:14b` pulled
- Brave Search API key ([get one here](https://brave.com/search/api/))
- Google Gemini API key with Veo 3.1 access ([Google AI Studio](https://aistudio.google.com/))

### Install

```bash
cd video_factory
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your API keys
```

### Pull the Ollama model

```bash
ollama pull qwen3:14b
```

## Usage

```bash
# Full pipeline: scrape -> script -> video
python main.py

# Scrape and summarize news only
python main.py --scrape-only

# Generate script from latest saved summary
python main.py --script-only

# Generate video from latest saved script
python main.py --video-only

# Custom duration (30-60 seconds) and topic count
python main.py --duration 30 --topics 5
```

## Configuration

All settings are in `config.py` and can be overridden via `.env`:

| Variable | Default | Description |
|---|---|---|
| `BRAVE_API_KEY` | - | Brave Search API key |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `qwen3:14b` | Ollama model for summarization/scripting |
| `GOOGLE_GEMINI_API_KEY` | - | Google Gemini API key for Veo 3.1 |
| `VIDEO_OUTPUT_DIR` | `./output/videos` | Where generated clips are saved |
| `SCRIPT_OUTPUT_DIR` | `./output/scripts` | Where scripts are saved |
| `VIDEO_ASPECT_RATIO` | `9:16` | Vertical for YouTube Shorts |
| `VIDEO_DURATION_SECONDS` | `8` | Duration per Veo clip (4, 6, or 8) |

## Project Structure

```
video_factory/
├── main.py              # Pipeline orchestrator
├── config.py            # Settings and env loading
├── requirements.txt
├── .env.example
├── scraper/
│   └── news_scraper.py  # Brave Search + Ollama summarization
├── scriptgen/
│   └── script_writer.py # Ollama script generation
├── videogen/
│   └── video_producer.py # Veo 3.1 video generation
└── output/
    ├── videos/          # Generated video clips
    ├── scripts/         # Saved scripts and summaries
    └── logs/            # Pipeline logs
```

## Output

Each run creates:
- A **news summary** JSON in `output/scripts/`
- A **video script** JSON with scenes, visual prompts, and narration
- A **project folder** in `output/videos/` containing the generated `.mp4` clips
- A **log file** in `output/logs/`
