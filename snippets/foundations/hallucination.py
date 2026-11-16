"""Hallucination: asking about documents the model has never seen.

Run: uv run python -m snippets.foundations.hallucination

Each region below is shown on a page, so it must read on its own: only the standard
library, the OpenAI client and names defined inside the region or shown before it.
Environment setup stays outside the regions, at the bottom.
"""

# region imports
from openai import OpenAI
# endregion imports

from grounded.config import load_env

# The same question as in `closed_book`, for scripts and tests. A test keeps them equal.
QUESTION = "Which fashion retailer launched the 'Circular Collection' to accompany their digital sustainability campaign?"


def closed_book_call(client):
    # region closed_book
    question = (
        "Which fashion retailer launched the 'Circular Collection' to accompany their digital sustainability campaign?"
    )
    closed = client.responses.create(
        model="gpt-6-luna",
        input=[{"role": "user", "content": question}],
        store=False,
    )
    print(closed.output_text)
    # endregion closed_book
    return closed


def ask_again(client, question):
    # region again
    answers = [
        client.responses.create(
            model="gpt-6-luna",
            input=[{"role": "user", "content": question}],
            store=False,
        ).output_text
        for _ in range(3)
    ]
    # endregion again
    return answers


def careful_calls(client, question):
    # region careful
    def ask_carefully(question):
        return client.responses.create(
            model="gpt-6-luna",
            input=[
                {
                    "role": "system",
                    "content": "Answer only if you are sure. Otherwise say you don't know.",
                },
                {"role": "user", "content": question},
            ],
            store=False,
        ).output_text

    circular = ask_carefully(question)
    feedback = ask_carefully("What is the goal of Feedback Loop Inc. and who founded it?")
    print(circular)
    print(feedback)
    # endregion careful
    return circular, feedback


def grounded_call(client, question):
    # region document
    import gzip
    import json

    with gzip.open("data/repliqa/documents.jsonl.gz", "rt") as f:
        documents = [json.loads(line) for line in f]
    document = next(d["text"] for d in documents if d["document_id"] == "judyzhpj")

    grounded = client.responses.create(
        model="gpt-6-luna",
        input=[
            {"role": "system", "content": "Answer from the document. If it doesn't say, say so."},
            {"role": "user", "content": f"Document:\n{document}\n\nQuestion: {question}"},
        ],
        store=False,
    )
    print(grounded.output_text)
    # endregion document
    return grounded


def main():
    # region client
    client = OpenAI()
    # endregion client
    closed_book_call(client)
    careful_calls(client, QUESTION)
    grounded_call(client, QUESTION)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
