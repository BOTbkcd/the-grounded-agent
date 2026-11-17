"""Embeddings: a text becomes a vector, and closeness of vectors is closeness of meaning.

Run: uv run python -m snippets.foundations.embeddings

Each region below is shown on a page, so it must read on its own: only the standard
library, the OpenAI client and names defined inside the region or shown before it.
Environment setup stays outside the regions, at the bottom.
"""

# region imports
from openai import OpenAI
# endregion imports

from grounded.config import load_env

question = "How do I get my money back?"

# region docs
docs = [
    "Refunds: return any item within 30 days and we will reimburse you in full.",
    "Shipping: orders arrive in 3 to 5 days. To get a tracking number, open the order page.",
    "Password reset: if you are locked out, use the reset link to get back into your account.",
    "Invoices: download a PDF invoice for any past order from the billing page.",
    "Cancel a subscription: open Settings, choose Plan, then select Cancel plan.",
]
# endregion docs


def shared_words():
    import re

    def words(text):
        return set(re.findall(r"[a-z0-9]+", text.lower()))

    overlaps = [(doc.split(":")[0], sorted(words(question) & words(doc))) for doc in docs]
    for name, shared in overlaps:
        print(name, shared)
    return overlaps


def embed_question(client):
    # region embed
    question = "How do I get my money back?"
    result = client.embeddings.create(model="text-embedding-3-small", input=question)
    question_vector = result.data[0].embedding
    print(len(question_vector))
    # endregion embed
    return question_vector


# region cosine
import numpy as np


def cosine(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
# endregion cosine


def score_docs(client, question_vector):
    # region scores
    result = client.embeddings.create(model="text-embedding-3-small", input=docs)
    doc_vectors = [item.embedding for item in result.data]

    for doc, vector in zip(docs, doc_vectors):
        print(f"{cosine(question_vector, vector):.2f}  {doc.split(':')[0]}")
    # endregion scores
    scores = [cosine(question_vector, vector) for vector in doc_vectors]
    return doc_vectors, scores


def three_measures(question_vector, doc_vectors):
    """Cosine, dot product and distance on the same vectors. Not shown on the page."""
    query = np.array(question_vector)
    vectors = np.array(doc_vectors)
    length = float(np.linalg.norm(query))
    by_cosine = [cosine(query, v) for v in vectors]
    by_dot = vectors @ query
    by_distance = np.linalg.norm(vectors - query, axis=1)
    rank = lambda scores: [int(i) for i in np.argsort(scores)]
    return (
        length,
        rank([-x for x in by_cosine]),
        rank(-by_dot),
        rank(by_distance),
    )


def look_alikes(client):
    # region look_alikes
    refund = "You can get a refund within 30 days."
    others = [
        "You are able to receive a refund within 30 days.",
        "You can get your money back for a month after buying.",
        "You cannot get a refund within 30 days.",
        "Quarterly earnings rose by four percent.",
    ]
    result = client.embeddings.create(model="text-embedding-3-small", input=[refund, *others])
    vectors = [item.embedding for item in result.data]

    scores = [cosine(vectors[0], vector) for vector in vectors[1:]]
    for other, score in zip(others, scores):
        print(f"{score:.2f}  {other}")
    # endregion look_alikes
    return others, scores


def other_model(client, question_vector):
    large = client.embeddings.create(
        model="text-embedding-3-large", input=question, dimensions=1536
    )
    large_vector = large.data[0].embedding
    print(len(large_vector), round(cosine(question_vector, large_vector), 2))
    return large_vector, cosine(question_vector, large_vector)


def main():
    # region client
    client = OpenAI()
    # endregion client
    shared_words()
    question_vector = embed_question(client)
    doc_vectors, _ = score_docs(client, question_vector)
    three_measures(question_vector, doc_vectors)
    look_alikes(client)
    other_model(client, question_vector)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
