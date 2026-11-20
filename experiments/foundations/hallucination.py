"""Record the example outputs on the hallucination page.

Not an experiment: the calls whose outputs the page quotes (the grounded answers and
the cutoff question). The grounded ones use the function the page shows. Writes
experiments/results/foundations/hallucination.json with the run date and versions.

Run: uv run python -m experiments.foundations.hallucination
Needs OPENAI_API_KEY. Makes three small calls.
"""

import json
from datetime import date
from importlib.metadata import version

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.hallucination import (
    QUESTION,
    STATUS_QUESTION,
    document,
    grounded_calls,
)

OUT = ROOT / "experiments" / "results" / "foundations" / "hallucination.json"
CUTOFF_PROMPT = "Who won the most recent men's FIFA World Cup? One sentence."


def run(client) -> dict:
    chat_model = model("chat").id
    grounded_limit, grounded_status = grounded_calls(client, document, QUESTION, STATUS_QUESTION)
    return {
        "run_date": date.today().isoformat(),
        "versions": {"openai": version("openai"), "model": chat_model},
        "grounded": {"limit": grounded_limit, "status": grounded_status},
        "cutoff": {
            "prompt": CUTOFF_PROMPT,
            "answer": client.responses.create(
                model=chat_model, input=CUTOFF_PROMPT, store=False
            ).output_text,
        },
    }


def main() -> None:
    result = run(OpenAI())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
