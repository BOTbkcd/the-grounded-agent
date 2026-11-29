"""Record the outputs quoted on the Langfuse tracing page.

Not an experiment: one two-turn conversation and one failing call, each made by the function
the page shows. The traces they leave in Langfuse are read back through its API and printed
as outlines (grounded/trace_outline.py). Writes experiments/results/foundations/tracing.json
with the run date and versions.

Run: uv run python -m experiments.foundations.tracing
Needs OPENAI_API_KEY and the Langfuse keys. Makes three small calls.
"""

import json
import os
from contextlib import redirect_stdout
from datetime import UTC, datetime
from importlib.metadata import version
from io import StringIO

from grounded.config import ROOT, load_env
from grounded.models import model
from grounded.trace_outline import fetch_observations, format_outline, input_shape
from snippets.foundations.graph_state import make_chat, make_model
from snippets.foundations.tracing import failed_call, traced_turns

os.environ.setdefault("COLUMNS", "100")  # rich wraps recorded output at this width
OUT = ROOT / "experiments" / "results" / "foundations" / "tracing.json"


def printed(fn, *args):
    """Run a page function and return what it printed, without the final newline."""
    buffer = StringIO()
    with redirect_stdout(buffer):
        result = fn(*args)
    return buffer.getvalue().rstrip("\n"), result


def generation(observations):
    return next(o for o in observations if o.type == "GENERATION")


def run() -> dict:
    started = datetime.now(UTC)
    answer, handler = printed(traced_turns, make_chat(make_model()))
    traces = fetch_observations(started, session_id="dana")
    first, second = traces.values()
    failure_text, _ = printed(failed_call, handler)
    (failed,) = fetch_observations(started, trace_id=handler.last_trace_id).values()

    usage = [generation(first).usage_details, generation(second).usage_details]
    return {
        "run_date": started.date().isoformat(),
        "versions": {
            "langfuse": version("langfuse"),
            "langgraph": version("langgraph"),
            "langchain-core": version("langchain-core"),
            "langchain-openai": version("langchain-openai"),
            "model": model("chat").id,
        },
        "session_id": "dana",
        "trace_ids": dict(zip(["first", "second"], traces)),
        "answer": answer,
        "first_outline": format_outline(first),
        "second_outline": format_outline(second),
        "first_input_tokens": usage[0]["input"],
        "second_input_tokens": usage[1]["input"],
        "second_input_shape": input_shape(generation(second)),
        "failure": failure_text,
        "failure_outline": format_outline(failed),
    }


def main() -> None:
    result = run()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
