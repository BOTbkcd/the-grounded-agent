"""Paths and environment loading shared by every script in the book."""

from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
CACHE_DIR = ROOT / ".cache"


def load_env() -> None:
    """Read .env from the repo root. Variables already set in the shell win."""
    load_dotenv(ROOT / ".env", override=False)
