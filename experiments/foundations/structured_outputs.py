"""Record the outputs quoted on the structured-outputs page.

Not an experiment: a handful of calls whose outputs the page quotes, each made by the
function the page shows. Writes experiments/results/foundations/structured_outputs.json
with the run date and versions.

Run: uv run python -m experiments.foundations.structured_outputs
Needs OPENAI_API_KEY. Makes about eight small calls.
"""

import json
import os
from contextlib import redirect_stdout
from datetime import date
from importlib.metadata import version
from io import StringIO

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.structured_outputs import (
    Ticket,
    check_some_tickets,
    late_order,
    tool_call,
    tool_result,
)

os.environ.setdefault("COLUMNS", "100")  # rich wraps recorded output at this width
OUT = ROOT / "experiments" / "results" / "foundations" / "structured_outputs.json"


def run(client) -> dict:
    shown = StringIO()
    with redirect_stdout(shown):
        late_order(client)
    messages, reply, call = tool_call(client)
    final = tool_result(client, messages, reply, call)
    mine, someone_elses, invented = check_some_tickets(Ticket)
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "openai": version("openai"),
            "pydantic": version("pydantic"),
            "model": model("chat").id,
        },
        "late_order": shown.getvalue().rstrip("\n"),
        "checks": {"mine": mine, "someone_elses": someone_elses, "invented": invented},
        "tool_call": f"{call.name}\n{call.arguments}",
        "tool_answer": final.output_text,
    }


def main() -> None:
    result = run(OpenAI())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
