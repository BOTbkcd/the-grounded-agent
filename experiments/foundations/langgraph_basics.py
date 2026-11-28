"""Record the outputs quoted on the LangGraph page.

Not an experiment: the graph runs are exact, and two calls reach a real model. Each output
comes from the function the page shows. Writes
experiments/results/foundations/langgraph_basics.json with the run date and versions.

Run: uv run python -m experiments.foundations.langgraph_basics
Needs OPENAI_API_KEY. Makes three small calls.
"""

import json
import os
from contextlib import redirect_stdout
from datetime import date
from importlib.metadata import version
from io import StringIO

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.langgraph_basics import (
    graph,
    keyword_miss,
    make_chat,
    make_classifier,
    make_model,
    messages_state_demo,
    overwrite_demo,
    run_graph,
    swap_classifier,
    two_questions,
    watch_run,
)

os.environ.setdefault("COLUMNS", "100")  # rich wraps recorded output at this width
OUT = ROOT / "experiments" / "results" / "foundations" / "langgraph_basics.json"


def printed(fn, *args):
    """Run a page function and return what it printed, without the final newline."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        fn(*args)
    return buffer.getvalue().rstrip("\n")


def run() -> dict:
    llm = make_model()
    miss = StringIO()
    with redirect_stdout(miss):
        email = keyword_miss(graph)
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langgraph": version("langgraph"),
            "langchain-core": version("langchain-core"),
            "langchain-openai": version("langchain-openai"),
            "model": model("chat").id,
        },
        "run": printed(run_graph, graph),
        "stream": printed(watch_run, graph),
        "keyword_miss": miss.getvalue().rstrip("\n"),
        "swap": printed(swap_classifier, email, make_classifier(llm)),
        "overwrite": printed(overwrite_demo),
        "messages_state": printed(messages_state_demo),
        "two_questions": printed(two_questions, make_chat(llm)),
    }


def main() -> None:
    result = run()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
