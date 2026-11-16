"""Tokens, context windows and what a call costs.

Run: uv run python -m snippets.foundations.tokens

Each region below is shown on a page, so it must read on its own: only the standard
library, tiktoken, the OpenAI client and names defined inside the region or shown
before it on the page.
"""

# region imports
import tiktoken
# endregion imports
from openai import OpenAI

from grounded.config import load_env

# region split
enc = tiktoken.encoding_for_model("gpt-5-mini")

def tokens(text):
    ids = enc.encode(text)
    pieces = [enc.decode([i]) for i in ids]
    return ids, pieces
# endregion split


# region growth
def input_per_call(chat):
    sizes, sent = [], 0
    for message in chat:
        sent += len(enc.encode(message["content"]))
        if message["role"] == "user":
            sizes.append(sent)
    return sizes
# endregion growth


def ask(client):
    # region usage
    reply = client.responses.create(
        model="gpt-5-mini",
        input=[
            {"role": "system", "content": "You help shop customers. Be brief."},
            {"role": "user", "content": "Hi, my order number is 4471. Where is it?"},
        ],
        store=False,
    )
    usage = reply.usage
    print("input:    ", usage.input_tokens)
    print("output:   ", usage.output_tokens)
    print("reasoning:", usage.output_tokens_details.reasoning_tokens)
    # endregion usage
    return usage


# region cost
def cost(usage, input_price, output_price):
    """Prices are per million tokens, from the provider's pricing page."""
    return (usage.input_tokens * input_price + usage.output_tokens * output_price) / 1_000_000
# endregion cost


def main():
    # region call
    ids, pieces = tokens("Hi, my order number is 4471.")
    print(len(ids), "tokens:", pieces)
    # endregion call
    # region client
    client = OpenAI()
    # endregion client
    ask(client)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
