"""Reasoning effort: what thinking costs and when it pays.

Run: uv run python -m snippets.foundations.reasoning

Each region below is shown on a page, so it must read on its own: only the standard
library, the OpenAI client and names defined inside the region or shown before it.
Environment setup stays outside the regions, at the bottom.
"""

# region imports
from openai import OpenAI
# endregion imports

from grounded.config import load_env

PRODUCT = 48713 * 29567


def product_at_none(client):
    # region no_reasoning
    question = "What is 48713 times 29567? Give the number only."
    reply = client.responses.create(
        model="gpt-6-luna",
        input=question,
        reasoning={"effort": "none"},
        store=False,
    )
    print(reply.output_text)
    # endregion no_reasoning
    return reply


def product_at_low(client):
    # region effort_call
    question = "What is 48713 times 29567? Give the number only."
    reply = client.responses.create(
        model="gpt-6-luna",
        input=question,
        reasoning={"effort": "low"},
        store=False,
    )
    print(reply.output_text)
    print("reasoning tokens:", reply.usage.output_tokens_details.reasoning_tokens)
    # endregion effort_call
    return reply


def capped_call(client):
    # region capped
    reply = client.responses.create(
        model="gpt-6-luna",
        input="What is 48713 times 29567? Give the number only.",
        reasoning={"effort": "high"},
        max_output_tokens=60,
        store=False,
    )
    print(reply.status, reply.incomplete_details.reason)
    print(repr(reply.output_text), reply.usage.output_tokens)
    # endregion capped
    return reply


def main():
    # region client
    client = OpenAI()
    # endregion client
    product_at_none(client)
    product_at_low(client)
    capped_call(client)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
