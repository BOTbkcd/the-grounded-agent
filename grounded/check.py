"""`uv run check-setup`: one command that tests every key and every configured model."""

import os
import sys

from grounded.config import load_env
from grounded.models import model

REQUIRED = [
    "OPENAI_API_KEY",
    "QDRANT_URL",
    "QDRANT_API_KEY",
    "LANGFUSE_PUBLIC_KEY",
    "LANGFUSE_SECRET_KEY",
]


def check_openai() -> str:
    from openai import OpenAI

    client = OpenAI()
    ids = [model(n).id for n in ("chat", "judge", "embedding")]
    for model_id in ids:
        client.models.retrieve(model_id)
    return "models found: " + ", ".join(ids)


def check_qdrant() -> str:
    from qdrant_client import QdrantClient

    client = QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.environ["QDRANT_API_KEY"])
    n = len(client.get_collections().collections)
    return f"{n} collection(s)"


def check_langfuse() -> str:
    from langfuse import Langfuse

    if not Langfuse().auth_check():
        raise RuntimeError("authentication failed")
    return "authenticated"


CHECKS = [("OpenAI", check_openai), ("Qdrant", check_qdrant), ("Langfuse", check_langfuse)]


def main() -> None:
    load_env()
    missing = [k for k in REQUIRED if not os.environ.get(k)]
    if missing:
        print("Missing in .env:", ", ".join(missing))
        print("Copy .env.example to .env and fill it in.")
        sys.exit(1)

    failed = 0
    for name, fn in CHECKS:
        try:
            print(f"ok    {name}: {fn()}")
        except Exception as e:  # noqa: BLE001  report every service, not just the first failure
            failed += 1
            print(f"FAIL  {name}: {type(e).__name__}: {e}")
    sys.exit(1 if failed else 0)
