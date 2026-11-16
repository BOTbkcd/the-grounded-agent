"""Hallucination: asking about a system the model has never seen.

Run: uv run python -m snippets.foundations.hallucination

Each region below is shown on a page, so it must read on its own: only the standard
library, the OpenAI client and names defined inside the region or shown before it.
Environment setup stays outside the regions, at the bottom.
"""

# region imports
from openai import OpenAI
# endregion imports

from grounded.config import load_env

# region document
document = """\
Brightwell Orders API: rate limits

Each API key can make 240 requests per minute by default.
Requests over the limit get HTTP 503 with a Retry-After header.
To raise the limit, email the platform team.
"""
# endregion document

# The same questions as in the regions below, for scripts and tests. A test keeps them equal.
QUESTION = "What is the default rate limit of the Brightwell Orders API?"
STATUS_QUESTION = "What HTTP status code does the Brightwell Orders API return when a request is rate limited?"


def closed_book_call(client):
    # region closed_book
    question = "What is the default rate limit of the Brightwell Orders API?"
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

    status_question = "What HTTP status code does the Brightwell Orders API return when a request is rate limited?"
    limit = ask_carefully(question)
    status = ask_carefully(status_question)
    print(limit)
    print(status)
    # endregion careful
    return limit, status


def grounded_calls(client, document, question, status_question):
    # region grounded
    def ask_with_document(question):
        return client.responses.create(
            model="gpt-6-luna",
            input=[
                {"role": "system", "content": "Answer from the document. If it doesn't say, say so."},
                {"role": "user", "content": f"Document:\n{document}\n\nQuestion: {question}"},
            ],
            store=False,
        ).output_text

    limit = ask_with_document(question)
    status = ask_with_document(status_question)
    print(limit)
    print(status)
    # endregion grounded
    return limit, status


def main():
    # region client
    client = OpenAI()
    # endregion client
    closed_book_call(client)
    careful_calls(client, QUESTION)
    grounded_calls(client, document, QUESTION, STATUS_QUESTION)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
