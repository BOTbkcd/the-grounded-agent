"""Record the outputs quoted on the structured-outputs page.

Not an experiment: a handful of calls whose outputs the page quotes, each made by the
function the page shows. Writes experiments/results/foundations/structured_outputs.json
with the run date and versions.

Run: uv run python -m experiments.foundations.structured_outputs
Needs OPENAI_API_KEY. Makes about eight small calls.
"""

import json
from datetime import date
from importlib.metadata import version

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.structured_outputs import (
    Ticket,
    capped_calls,
    check_some_tickets,
    late_order,
    no_order_number,
    no_order_number_again,
    nullable_ticket,
    tool_call,
)

OUT = ROOT / "experiments" / "results" / "foundations" / "structured_outputs.json"


def run(client) -> dict:
    _, late = late_order(client)
    email, required = no_order_number(client)
    nullable = no_order_number_again(client, email, nullable_ticket())
    thinking_ate_it, cut_mid_json = capped_calls(client, email)
    call = tool_call(client)
    mine, someone_elses, invented = check_some_tickets(Ticket)
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "openai": version("openai"),
            "pydantic": version("pydantic"),
            "model": model("chat").id,
        },
        "late_order": late.model_dump_json(indent=2),
        "no_order_number": {"email": email, "required": required.model_dump_json(indent=2), "order_id": required.order_id},
        "no_order_number_nullable": nullable.model_dump_json(indent=2),
        "checks": {"mine": mine, "someone_elses": someone_elses, "invented": invented},
        "capped": {"thinking_ate_it": str(thinking_ate_it), "cut_mid_json": str(cut_mid_json)},
        "tool_call": f"{call.name}\n{call.arguments}",
    }


def main() -> None:
    result = run(OpenAI())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
