import math
from types import SimpleNamespace

import numpy as np
import pytest

from snippets.foundations.embeddings import (
    cosine,
    docs,
    embed_question,
    look_alikes,
    other_model,
    question,
    score_docs,
    shared_words,
    three_measures,
)


class FakeClient:
    """Records every embeddings request and returns a tiny vector per input text."""

    def __init__(self):
        self.bodies = []
        self.embeddings = SimpleNamespace(create=self._create)

    def _create(self, **body):
        self.bodies.append(body)
        texts = body["input"] if isinstance(body["input"], list) else [body["input"]]
        data = [SimpleNamespace(embedding=[float(len(t)), 1.0, 0.0]) for t in texts]
        return SimpleNamespace(data=data)


def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def test_the_refund_entry_shares_no_word_with_the_question():
    overlaps = dict(shared_words())
    assert overlaps["Refunds"] == []
    assert overlaps["Shipping"] == ["get"]
    assert overlaps["Password reset"] == ["back", "get"]


def test_the_question_goes_out_alone_and_the_entries_together():
    client = FakeClient()
    question_vector = embed_question(client)
    doc_vectors, scores = score_docs(client, question_vector)
    asked, entries = client.bodies
    assert asked["model"] == entries["model"] == "text-embedding-3-small"
    assert asked["input"] == question and entries["input"] == docs
    assert len(question_vector) == 3 and len(doc_vectors) == len(scores) == len(docs)


def test_the_worked_example_in_the_math_note():
    a, b = [3, 4], [5, 0]
    assert np.dot(a, b) == 15
    assert cosine(a, b) == pytest.approx(0.6)
    assert sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5 == pytest.approx(20**0.5)
    assert np.dot([6, 8], b) == 30 and cosine([6, 8], b) == pytest.approx(0.6)


def test_scores_come_back_in_the_order_of_the_docs():
    vectors = [unit([1, 1, 0]), unit([1, 0, 0]), unit([0, 1, 0]), unit([1, 2, 0]), unit([-1, 0, 0])]

    class Client:
        embeddings = SimpleNamespace(
            create=lambda **body: SimpleNamespace(
                data=[SimpleNamespace(embedding=v) for v in vectors]
            )
        )

    _, scores = score_docs(Client, unit([1, 0, 0]))
    assert scores.index(max(scores)) == 1
    assert scores[4] == pytest.approx(-1.0)


def test_unit_vectors_rank_the_same_by_cosine_dot_and_distance():
    q = unit([1, 0.2, 0.1])
    vectors = [unit(v) for v in ([1, 1, 0], [1, 0, 0.3], [0, 1, 1], [0.5, 0.2, 0.1], [-1, 0, 1])]
    length, by_cosine, by_dot, by_distance = three_measures(q, vectors)
    assert length == pytest.approx(1.0)
    assert by_cosine == by_dot == by_distance


def test_look_alikes_compares_each_sentence_with_the_refund_sentence():
    client = FakeClient()
    others, scores = look_alikes(client)
    (body,) = client.bodies
    assert body["input"][0] == "You can get a refund within 30 days."
    assert body["input"][1:] == others and len(scores) == 4
    assert "You cannot get a refund within 30 days." in others


def test_the_other_model_is_asked_for_the_same_number_of_dimensions():
    client = FakeClient()
    other_model(client, [1.0, 1.0, 0.0])
    (body,) = client.bodies
    assert body["model"] == "text-embedding-3-large" and body["dimensions"] == 1536
    assert body["input"] == question
