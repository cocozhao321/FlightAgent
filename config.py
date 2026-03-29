import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Paths
ROOT_DIR = Path(__file__).parent
KB_DIR = ROOT_DIR / "kb_contents"
CHROMA_DIR = ROOT_DIR / "kb"

# Models
EMBED_MODEL = "intfloat/multilingual-e5-small"
CLAUDE_MODEL = "claude-sonnet-4-6"
TOP_K = 5  # number of KB chunks to retrieve per query

# Anthropic
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

# Serpapi
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")

# Flight search cache (saves Serpapi calls)
FLIGHT_CACHE_TTL_HOURS = 4  # cached results expire after this many hours
