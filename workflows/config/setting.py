import os

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

if load_dotenv:
    load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.chatanywhere.tech/v1")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
REMOVEBG_API_KEY = os.getenv("REMOVEBG_API_KEY", "")
RUNNINGHUB_API_KEY = os.getenv("RUNNINGHUB_API_KEY", "")

SHOPIFY_SHOP_URL = os.getenv("SHOPIFY_SHOP_URL", "")
SHOPIFY_ACCESS_TOKEN = os.getenv("SHOPIFY_ACCESS_TOKEN", "")
SHOPIFY_IMAGE_URL_PREFIX = os.getenv("SHOPIFY_IMAGE_URL_PREFIX", "")

# Backward-compatible aliases used by the existing workflow modules.
API_KEY = OPENAI_API_KEY
GEMINI = GEMINI_API_KEY
removebg = REMOVEBG_API_KEY


def require_env(value: str, name: str) -> str:
    """Return a configured value or raise a clear setup error."""
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value
