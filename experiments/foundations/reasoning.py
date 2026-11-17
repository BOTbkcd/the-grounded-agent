"""Record the outputs quoted on the reasoning-effort page.

Not an experiment: four calls whose outputs the page quotes, each made by the function
the page shows. Writes experiments/results/foundations/reasoning.json with the run date
and versions.

Run: uv run python -m experiments.foundations.reasoning
Needs OPENAI_API_KEY. Makes four small calls.
"""

import json
from datetime import date
from importlib.metadata import version

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.reasoning import capped_call, product_at_low, product_at_none

OUT = ROOT / "experiments" / "results" / "foundations" / "reasoning.json"


def run(client) -> dict:
    low = product_at_low(client)
    capped = capped_call(client)
    return {
        "run_date": date.today().isoformat(),
        "versions": {"openai": version("openai"), "model": model("chat").id},
        "product_at_none": [product_at_none(client).output_text.strip() for _ in range(2)],
        "product_at_low": {
            "answer": low.output_text.strip(),
            "reasoning_tokens": low.usage.output_tokens_details.reasoning_tokens,
        },
        "capped": {
            "max_output_tokens": 60,
            "status": capped.status,
            "reason": capped.incomplete_details.reason,
            "text": capped.output_text,
            "output_tokens": capped.usage.output_tokens,
            "reasoning_tokens": capped.usage.output_tokens_details.reasoning_tokens,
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
