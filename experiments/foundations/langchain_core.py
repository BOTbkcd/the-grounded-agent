"""Record the outputs quoted on the langchain-core page.

Not an experiment: a handful of calls whose outputs the page quotes, each made by the
function the page shows. The request captures run offline. Writes
experiments/results/foundations/langchain_core.json with the run date and versions.

Run: uv run python -m experiments.foundations.langchain_core
Needs OPENAI_API_KEY. Makes about eleven small calls.
"""

import json
from contextlib import redirect_stdout
from datetime import date
from importlib.metadata import version
from io import StringIO

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.langchain_core import (
    conversation,
    cut_off,
    first_call,
    make_model,
    read_ticket,
    replayed_history,
    reply_shape,
    show_default_request,
    show_explicit_request,
    show_schema_request,
    show_tool_definitions,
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


def run() -> dict:
    llm = make_model()
    _, first = first_call(llm)
    with_tools, messages, wants_tool = tool_request(llm)
    history, _ = conversation(llm)
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langchain-core": version("langchain-core"),
            "langchain-openai": version("langchain-openai"),
            "model": model("chat").id,
        },
        "default_request": printed(show_default_request),
        "explicit_request": printed(show_explicit_request),
        "reply_shape": printed(reply_shape, first),
        "conversation": printed(lambda: conversation(llm)),
        "replayed_history": printed(replayed_history, history),
        "tool_definitions": printed(show_tool_definitions),
        "tool_request": str(wants_tool.tool_calls),
        "tool_result": printed(tool_result, with_tools, messages, wants_tool),
        "ticket": printed(read_ticket, llm),
        "schema_request": printed(show_schema_request),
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
