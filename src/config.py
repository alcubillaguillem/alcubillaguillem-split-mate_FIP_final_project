"""Settings read from the environment (and from .env when it exists). Nothing secret is hard-coded."""
import os

from dotenv import load_dotenv

load_dotenv()


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def public_base_url() -> str:
    return get("PUBLIC_BASE_URL", "http://localhost:3000").rstrip("/")


def cookies_secure() -> bool:
    return public_base_url().startswith("https://")
