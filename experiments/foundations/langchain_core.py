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
import os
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
    explicit_request,
    first_call,
    make_model,
    read_ticket,
    reply_shape,
    schema_request,
    tool_request,
    tool_result,
)

os.environ.setdefault("COLUMNS", "100")  # rich wraps recorded output at this width
OUT = ROOT / "experiments" / "results" / "foundations" / "langchain_core.json"


def printed(fn, *args):
    """Run a page function and return what it printed, without the final newline."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        fn(*args)
    return buffer.getvalue().rstrip("\n")


def as_request(sent: dict) -> str:
    return f"POST {sent['path']}\n{json.dumps(sent['body'], indent=2)}"


def run() -> dict:
    llm = make_model()
    history, first = first_call(llm)
    request_output = StringIO()
    with redirect_stdout(request_output):
        with_tools, messages, wants_tool = tool_request(llm)

    (explicit,) = requests_sent(lambda: explicit_request(make_model(), history))
    (schema,) = requests_sent(lambda: schema_request(make_model()))

    ticket_format = schema["body"]["text"]["format"]

    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langchain-core": version("langchain-core"),
            "langchain-openai": version("langchain-openai"),
            "model": model("chat").id,
        },
        "explicit_request": as_request(explicit),
        "reply_shape": printed(reply_shape, first),
        "conversation": printed(lambda: conversation(llm)),
        "tool_request": request_output.getvalue().rstrip("\n"),
        "tool_result": printed(tool_result, with_tools, messages, wants_tool),
        "ticket": printed(read_ticket, llm),
        "schema_request": json.dumps({"text": {"format": ticket_format}}, indent=2),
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
