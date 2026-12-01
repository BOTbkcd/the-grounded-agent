"""Record the outputs quoted on the page about reducers, checkpoints and threads.

Not an experiment: the graph runs are exact, and one call reaches a real model. Each output
comes from the function the page shows. Writes
experiments/results/foundations/graph_state.json with the run date and versions.

Run: uv run python -m experiments.foundations.graph_state
Needs OPENAI_API_KEY. Makes two small calls.
"""

import json
import os
from contextlib import redirect_stdout
from datetime import date
from importlib.metadata import version
from io import StringIO

from rich import get_console

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.graph_state import (
    make_chat,
    make_intake_graph,
    make_model,
    messages_alone,
    notes_conflict,
    notes_joined,
    show_history,
    two_threads,
)

os.environ.setdefault("COLUMNS", "100")  # rich wraps recorded output at this width
OUT = ROOT / "experiments" / "results" / "foundations" / "graph_state.json"


def printed(fn, *args):
    """Run a page function and return what it printed, without the final newline."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        fn(*args)
    return buffer.getvalue().rstrip("\n")


def printed_at_width(width, fn, *args):
    """Like `printed`, with rich wrapping at `width`, so each checkpoint nests the same way."""
    console = get_console()
    before = console.width
    console.width = width
    try:
        return printed(fn, *args)
    finally:
        console.width = before


def run() -> dict:
    llm = make_model()
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langgraph": version("langgraph"),
            "langgraph-checkpoint": version("langgraph-checkpoint"),
            "langchain-core": version("langchain-core"),
            "langchain-openai": version("langchain-openai"),
            "model": model("chat").id,
        },
        "conflict": printed(notes_conflict),
        "joined": printed(notes_joined),
        "messages_alone": printed(messages_alone),
        "history": printed_at_width(45, show_history, make_intake_graph()),
        "two_threads": printed(two_threads, make_chat(llm)),
    }


def main() -> None:
    result = run()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
