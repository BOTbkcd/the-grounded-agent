"""The book's embedder: OpenAI embeddings through langchain-openai, with the disk cache."""

from langchain_openai import OpenAIEmbeddings

from grounded.config import load_env
from grounded.embedding_cache import EmbeddingCache, embed_cached
from grounded.models import model


def embed_texts(texts: list[str], cache: EmbeddingCache | None = None) -> list[list[float]]:
    load_env()
    m = model("embedding")
    client = OpenAIEmbeddings(model=m.id, dimensions=m.dimensions)
    return embed_cached(
        texts, client.embed_documents, model=m.id, dimensions=m.dimensions, cache=cache
    )
