"""Record the example outputs on the hallucination page.

Not an experiment: a handful of calls whose outputs the page quotes. Each one uses the
function the page shows, so the quoted answer comes from the code on the page. Writes
experiments/results/foundations/hallucination.json with the run date and versions.

Run: uv run python -m experiments.foundations.hallucination
Needs OPENAI_API_KEY. Makes about 12 small calls.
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
    ask_again,
    careful_calls,
    closed_book_call,
    document,
    grounded_calls,
)

OUT = ROOT / "experiments" / "results" / "foundations" / "hallucination.json"
CUTOFF_PROMPT = "Who won the most recent men's FIFA World Cup? One sentence."


def run(client) -> dict:
    chat_model = model("chat").id
    closed = closed_book_call(client)
    limit, status = careful_calls(client, QUESTION)
    grounded_limit, grounded_status = grounded_calls(client, document, QUESTION, STATUS_QUESTION)
    return {
        "run_date": date.today().isoformat(),
        "versions": {"openai": version("openai"), "model": chat_model},
        "question": QUESTION,
        "status_question": STATUS_QUESTION,
        "closed": closed.output_text,
        "repeat": ask_again(client, QUESTION),
        "careful": {"limit": limit, "status": status},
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
