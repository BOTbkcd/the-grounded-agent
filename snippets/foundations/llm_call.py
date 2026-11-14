"""What an LLM call is: one stateless request with a list of messages, one reply.

Run: uv run python -m snippets.foundations.llm_call

Each region below is shown on a page, so it must read on its own: only the standard
library, the OpenAI client and names defined inside the region or shown before it.
Environment setup stays outside the regions, at the bottom.
"""

# region imports
import os

from openai import OpenAI
# endregion imports

from grounded.config import load_env
from grounded.models import model


def first_call(client):
    # region request
    response = client.responses.create(
        model=os.environ["CHAT_MODEL"],
        input=[
            {"role": "system", "content": "You help shop customers. Be brief."},
            {"role": "user", "content": "Hi, my order number is 4471."},
        ],
        store=False,
    )
    # endregion request
    return response


def second_call_alone(client):
    # region forgets
    response = client.responses.create(
        model=os.environ["CHAT_MODEL"],
        input=[
            {"role": "system", "content": "You help shop customers. Be brief."},
            {"role": "user", "content": "What is my order number?"},
        ],
        store=False,
    )
    # endregion forgets
    return response


def second_call_with_history(client, first):
    # region remembers
    response = client.responses.create(
        model=os.environ["CHAT_MODEL"],
        input=[
            {"role": "system", "content": "You help shop customers. Be brief."},
            # highlight-start
            {"role": "user", "content": "Hi, my order number is 4471."},
            {"role": "assistant", "content": first.output_text},
            # highlight-end
            {"role": "user", "content": "What is my order number?"},
        ],
        store=False,
    )
    # endregion remembers
    return response


# region turn
def turn(client, history, text):
    history.append({"role": "user", "content": text})
    response = client.responses.create(
        model=os.environ["CHAT_MODEL"],
        input=history,
        store=False,
    )
    history.append({"role": "assistant", "content": response.output_text})
    return response
# endregion turn


def main():
    # region client
    client = OpenAI()
    # endregion client
    first = first_call(client)
    runs = [
        ("call 1", first),
        ("call 2, alone", second_call_alone(client)),
        ("call 2, with history", second_call_with_history(client, first)),
    ]
    for label, response in runs:
        print(f"{label}: {response.usage.input_tokens} input tokens")
        print(f"  reply: {response.output_text}")


if __name__ == "__main__":
    load_env()
    os.environ.setdefault("CHAT_MODEL", model("chat").id)  # default from .env.example
    main()
