"""On-disk embedding cache.

An entry is keyed by the SHA-256 of the text, the model id and the dimensions, so
changing any of the three never returns a stale vector. Embed the corpus once, then
every experiment that reuses a chunk reads it from disk.
"""

import hashlib
import sqlite3
from array import array
from collections.abc import Callable
from pathlib import Path

from grounded.config import CACHE_DIR

EmbedFn = Callable[[list[str]], list[list[float]]]


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class EmbeddingCache:
    def __init__(self, path: Path | str = CACHE_DIR / "embeddings.sqlite") -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS embeddings ("
            " content_hash TEXT NOT NULL, model TEXT NOT NULL, dimensions INTEGER NOT NULL,"
            " vector BLOB NOT NULL, PRIMARY KEY (content_hash, model, dimensions))"
        )
        self.hits = 0
        self.misses = 0

    def get(self, hashes: list[str], model: str, dimensions: int) -> dict[str, list[float]]:
        found: dict[str, list[float]] = {}
        for i in range(0, len(hashes), 500):  # stay under SQLite's variable limit
            part = hashes[i : i + 500]
            marks = ",".join("?" * len(part))
            rows = self._db.execute(
                f"SELECT content_hash, vector FROM embeddings"
                f" WHERE model=? AND dimensions=? AND content_hash IN ({marks})",
                [model, dimensions, *part],
            )
            for h, blob in rows:
                vec = array("f")
                vec.frombytes(blob)
                found[h] = vec.tolist()
        return found

    def put(self, items: dict[str, list[float]], model: str, dimensions: int) -> None:
        self._db.executemany(
            "INSERT OR REPLACE INTO embeddings VALUES (?, ?, ?, ?)",
            [(h, model, dimensions, array("f", v).tobytes()) for h, v in items.items()],
        )
        self._db.commit()


# region embed_cached
def embed_cached(
    texts: list[str],
    embed: EmbedFn,
    *,
    model: str,
    dimensions: int,
    cache: EmbeddingCache | None = None,
    batch_size: int = 256,
) -> list[list[float]]:
    """Embed texts, calling `embed` only for texts that are not cached yet."""
    cache = cache or EmbeddingCache()
    hashes = [content_hash(t) for t in texts]
    have = cache.get(list(set(hashes)), model, dimensions)

    todo: dict[str, str] = {}
    for h, t in zip(hashes, texts):
        if h not in have:
            todo.setdefault(h, t)
    cache.hits += sum(1 for h in hashes if h in have)
    cache.misses += len(hashes) - sum(1 for h in hashes if h in have)

    items = list(todo.items())
    for i in range(0, len(items), batch_size):
        batch = items[i : i + batch_size]
        vectors = embed([t for _, t in batch])
        new = {h: v for (h, _), v in zip(batch, vectors)}
        cache.put(new, model, dimensions)
        have.update(new)
    return [have[h] for h in hashes]
# endregion embed_cached
