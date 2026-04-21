import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v is not None and v != "" else default


DATABASE_URL = _env(
    "DATABASE_URL",
    "postgresql+asyncpg://app:app@localhost:5432/events",
)
REDIS_HOST = _env("REDIS_HOST", "localhost")
REDIS_PORT = int(_env("REDIS_PORT", "6379") or "6379")
REDIS_DB = int(_env("REDIS_DB", "0") or "0")

FRANKFURTER_BASE = _env("FRANKFURTER_BASE", "https://api.frankfurter.app")
