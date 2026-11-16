"""How fast does a chat's input grow? Records one real chat, then counts it.

Runs a 20-turn support chat with the book's chat model. Every call resends the
whole history, as a chat without server-side state must. For each call it saves
what `usage` reported, and the input tokens counted locally with the
`input_per_call` function shown on the page. Writes
experiments/results/foundations/conversation_growth.json with the run date and
versions; the page reads its numbers from that file.

Needs OPENAI_API_KEY. Makes 20 small calls.
"""

import json
from datetime import date
from importlib.metadata import version

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.tokens import enc, input_per_call

OUT = ROOT / "experiments" / "results" / "foundations" / "conversation_growth.json"

SYSTEM = "You help shop customers. Be brief."

# One customer, one order, twenty questions. Short and ordinary on purpose:
# the point is how the history grows, not what is asked.
QUESTIONS = [
    "Hi, my order number is 4471.",
    "Where is it right now?",
    "When will it arrive?",
    "Can I change the delivery address?",
    "It's 12 Park Lane, flat 3.",
    "Can you leave it with a neighbour if I'm out?",
    "What if it arrives damaged?",
    "How do returns work?",
    "Do I pay for return shipping?",
    "How long do refunds take?",
    "Can I add another item to the same order?",
    "It's the blue travel mug.",
    "Is it in stock?",
    "Does adding it change the delivery date?",
    "Can I use a discount code?",
    "The code is SPRING10.",
    "What's my new total?",
    "Can I pay with a gift card instead?",
    "Please send me a summary of my order.",
    "What was my order number again?",
]


def record(client, chat_model: str) -> tuple[list[dict], list[dict]]:
    chat = [{"role": "system", "content": SYSTEM}]
    calls = []
    for question in QUESTIONS:
        chat.append({"role": "user", "content": question})
        reply = client.responses.create(model=chat_model, input=chat, store=False)
        chat.append({"role": "assistant", "content": reply.output_text})
        u = reply.usage
        calls.append({
            "input_tokens": u.input_tokens,
            "output_tokens": u.output_tokens,
            "reasoning_tokens": u.output_tokens_details.reasoning_tokens,
        })
    return chat, calls


def run(client) -> dict:
    chat_model = model("chat").id
    chat, calls = record(client, chat_model)
    for call, counted in zip(calls, input_per_call(chat)):
        call["counted_input_tokens"] = counted
    billed = [c["input_tokens"] for c in calls]
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "openai": version("openai"),
            "tiktoken": version("tiktoken"),
            "encoding": enc.name,
            "model": chat_model,
        },
        "turns": len(calls),
        "calls": calls,
        "first_input": billed[0],
        "last_input": billed[-1],
        "total_input": sum(billed),
        "last_output": calls[-1]["output_tokens"],
        "total_output": sum(c["output_tokens"] for c in calls),
        "chat": chat,
    }


def main() -> None:
    result = run(OpenAI())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"{result['turns']} calls: first input {result['first_input']}, "
          f"last {result['last_input']}, all together {result['total_input']:,}")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
