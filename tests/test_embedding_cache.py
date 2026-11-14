from grounded.embedding_cache import EmbeddingCache, embed_cached


def fake_embedder():
    calls: list[list[str]] = []

    def embed(texts: list[str]) -> list[list[float]]:
        calls.append(list(texts))
        return [[float(len(t)), 1.0] for t in texts]

    return embed, calls


def test_second_call_reads_from_cache():
    embed, calls = fake_embedder()
    cache = EmbeddingCache(":memory:")
    first = embed_cached(["a", "bb"], embed, model="m", dimensions=2, cache=cache)
    second = embed_cached(["a", "bb"], embed, model="m", dimensions=2, cache=cache)
    assert first == second == [[1.0, 1.0], [2.0, 1.0]]
    assert len(calls) == 1
    assert (cache.hits, cache.misses) == (2, 2)


def test_duplicates_are_embedded_once_and_order_is_kept():
    embed, calls = fake_embedder()
    out = embed_cached(
        ["a", "bb", "a"], embed, model="m", dimensions=2, cache=EmbeddingCache(":memory:")
    )
    assert [v[0] for v in out] == [1.0, 2.0, 1.0]
    assert calls == [["a", "bb"]]


def test_model_and_dimensions_are_part_of_the_key():
    embed, calls = fake_embedder()
    cache = EmbeddingCache(":memory:")
    embed_cached(["a"], embed, model="m1", dimensions=2, cache=cache)
    embed_cached(["a"], embed, model="m2", dimensions=2, cache=cache)
    embed_cached(["a"], embed, model="m1", dimensions=4, cache=cache)
    assert len(calls) == 3


def test_batches_respect_batch_size():
    embed, calls = fake_embedder()
    embed_cached(
        [str(i) for i in range(5)],
        embed,
        model="m",
        dimensions=2,
        cache=EmbeddingCache(":memory:"),
        batch_size=2,
    )
    assert [len(c) for c in calls] == [2, 2, 1]
