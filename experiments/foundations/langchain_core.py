"""Record the outputs quoted on the langchain-core page.

Not an experiment: a handful of calls whose outputs the page quotes, each made by the
function the page shows. Most calls go to the real API. The requests the page shows
are recorded by pointing the same page code at a stand-in server on this machine
(grounded/request_recorder.py), so they cost nothing. Writes
experiments/results/foundations/langchain_core.json with the run date and versions.

Run: uv run python -m experiments.foundations.langchain_core
Needs OPENAI_API_KEY. Makes about eight small calls.
"""

import json
from contextlib import redirect_stdout
from datetime import date
from importlib.metadata import version
from io import StringIO

from grounded.config import ROOT, load_env
from grounded.models import model
from grounded.request_recorder import requests_sent
from snippets.foundations.langchain_core import (
    conversation,
    cut_off,
    default_request,
    explicit_request,
    first_call,
    make_model,
    read_ticket,
    replayed_history,
    reply_shape,
    schema_request,
    tool_definitions,
    tool_request,
    tool_result,
)

OUT = ROOT / "experiments" / "results" / "foundations" / "langchain_core.json"


def printed(fn, *args):
    """Run a page function and return what it printed, without the final newline."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        fn(*args)
    return buffer.getvalue().rstrip("\n")


def as_request(sent: dict) -> str:
    return f"POST {sent['path']}\n{json.dumps(sent['body'], indent=2)}"


def flat(value, prefix=""):
    """Every nested key of a dict as 'a.b.c: value' lines, for comparing two requests."""
    if isinstance(value, dict):
        lines = []
        for key, inner in value.items():
            lines += flat(inner, f"{prefix}{key}.")
        return lines
    return [f"{prefix[:-1]}: {json.dumps(value)}"]


def run() -> dict:
    llm = make_model()
    history, first = first_call(llm)
    with_tools, messages, wants_tool = tool_request(llm)
    conversation_history, _ = conversation(llm)

    (default,) = requests_sent(lambda: default_request(history))
    (explicit,) = requests_sent(lambda: explicit_request(make_model(), history))
    plain, strict = requests_sent(lambda: tool_definitions(make_model()))
    (schema,) = requests_sent(lambda: schema_request(make_model()))
    (replayed,) = requests_sent(lambda: replayed_history(make_model(), conversation_history))

    plain_tool = plain["body"]["tools"][0]
    strict_tool = strict["body"]["tools"][0]
    added = [line for line in flat(strict_tool) if line not in flat(plain_tool)]
    ticket_format = schema["body"]["text"]["format"]

    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langchain-core": version("langchain-core"),
            "langchain-openai": version("langchain-openai"),
            "model": model("chat").id,
        },
        "default_request": as_request(default),
        "explicit_request": as_request(explicit),
        "reply_shape": printed(reply_shape, first),
        "conversation": printed(lambda: conversation(llm)),
        "replayed_history": "input items: "
        + ", ".join(item["type"] for item in replayed["body"]["input"]),
        "tool_definition": json.dumps(plain_tool, indent=2),
        "strict_adds": "\n".join(added),
        "tool_request": str(wants_tool.tool_calls),
        "tool_result": printed(tool_result, with_tools, messages, wants_tool),
        "ticket": printed(read_ticket, llm),
        "schema_request": "\n".join(
            [
                f"type: {ticket_format['type']}",
                f"strict: {json.dumps(ticket_format['strict'])}",
                f"required: {json.dumps(ticket_format['schema']['required'])}",
            ]
        ),
        "cut_off": printed(cut_off),
    }


def main() -> None:
    result = run()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
