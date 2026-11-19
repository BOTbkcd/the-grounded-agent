"""Record the output quoted on the tokens page.

Not an experiment: one call whose printed usage the page quotes, made by the function the
page shows. Writes experiments/results/foundations/tokens.json with the run date and
versions.

Run: uv run python -m experiments.foundations.tokens
Needs OPENAI_API_KEY. Makes one small call.
"""

import contextlib
import io
import json
from datetime import date
from importlib.metadata import version

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.tokens import ask

OUT = ROOT / "experiments" / "results" / "foundations" / "tokens.json"


def run(client) -> dict:
    printed = io.StringIO()
    with contextlib.redirect_stdout(printed):
        usage = ask(client)
    reasoning = usage.output_tokens_details.reasoning_tokens
    return {
        "run_date": date.today().isoformat(),
        "versions": {"openai": version("openai"), "model": model("chat").id},
        "printed": printed.getvalue().rstrip("\n"),
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "reasoning_tokens": reasoning,
        "reply_tokens": usage.output_tokens - reasoning,
    }


def main() -> None:
    result = run(OpenAI())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    load_env()
    main()
