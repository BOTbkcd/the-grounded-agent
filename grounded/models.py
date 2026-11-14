"""Model names live in `.env.example` and nowhere else.

The site reads the same file, so a page never hard-codes a model name. Set a variable
in `.env` or the shell to override it for your own runs.
"""

import os
from dataclasses import dataclass

from dotenv import dotenv_values

from grounded.config import ROOT, load_env

_VARS = {
    "chat": "CHAT_MODEL",
    "judge": "JUDGE_MODEL",
    "embedding": "EMBEDDING_MODEL",
}


@dataclass(frozen=True)
class Model:
    id: str
    dimensions: int | None = None


def model(name: str) -> Model:
    """name: "chat", "judge" or "embedding"."""
    load_env()
    defaults = dotenv_values(ROOT / ".env.example")

    def get(var: str) -> str:
        return os.environ.get(var) or defaults[var] or ""

    dims = int(get("EMBEDDING_DIMENSIONS")) if name == "embedding" else None
    return Model(id=get(_VARS[name]), dimensions=dims)
