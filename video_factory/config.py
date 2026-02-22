import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Brave Search
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY", "")

# Ollama
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:14b")

# Google Gemini / Veo
GOOGLE_GEMINI_API_KEY = os.getenv("GOOGLE_GEMINI_API_KEY", "")

# Output directories
BASE_DIR = Path(__file__).parent
VIDEO_OUTPUT_DIR = Path(os.getenv("VIDEO_OUTPUT_DIR", BASE_DIR / "output" / "videos"))
SCRIPT_OUTPUT_DIR = Path(os.getenv("SCRIPT_OUTPUT_DIR", BASE_DIR / "output" / "scripts"))
LOG_OUTPUT_DIR = Path(os.getenv("LOG_OUTPUT_DIR", BASE_DIR / "output" / "logs"))

# Ensure output dirs exist
VIDEO_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SCRIPT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Search topics for defense/tech/AI content
SEARCH_TOPICS = [
    "defense technology breakthrough",
    "military AI artificial intelligence",
    "defense tech startup innovation",
    "AI agents autonomous systems",
    "future warfare technology",
    "cybersecurity defense innovation",
    "drone technology military",
    "space defense technology",
    "quantum computing defense",
    "robotics military applications",
]

# Video settings
VIDEO_DURATION_SECONDS = 8  # Veo 3.1 supports 4, 6, or 8 seconds per clip
VIDEO_ASPECT_RATIO = "9:16"  # Vertical for YouTube Shorts
NUM_CLIPS_PER_VIDEO = 5  # Generate multiple clips to assemble a 30-60s short
