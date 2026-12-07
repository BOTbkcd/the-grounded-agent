"""Record the outputs quoted on the golden-set page.

Not an experiment: one model call (the generation the page shows) and the checks the
page runs on its result. Writes experiments/results/foundations/golden_set.json with the
run date and versions. The cases it checks against are the ones that exist before any
generated case is added (data/fernhill/cases.jsonl, source other than "generated").

Run: uv run python -m experiments.foundations.golden_set
Needs OPENAI_API_KEY. Makes one model call.
"""

import json
import os
from contextlib import redirect_stdout
from datetime import date
from importlib.metadata import version
from io import StringIO

from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.golden_set import (
    check_draft,
    check_drafts,
    check_made_up,
    generate,
    load_cases,
    load_help_center,
    made_up_drafts,
    uncovered,
)

os.environ.setdefault("COLUMNS", "100")  # rich wraps recorded output at this width
# The first prompt asked for "the short fact a correct reply must contain". The model wrote
# whole sentences, and the page's check flagged 12 of its 14 answerable drafts (run
# 2026-12-07 on the model below). The page shows the tightened prompt; these numbers
# were read off that first run before the prompt changed.
FIRST_ATTEMPT = {
    "asked_for": "the short fact a correct reply must contain",
    "answerable_drafts": 14,
    "flagged_expected_not_in_support": 12,
}
OUT = ROOT / "experiments" / "results" / "foundations" / "golden_set.json"


def printed(fn, *args):
    buffer = StringIO()
    with redirect_stdout(buffer):
        fn(*args)
    return buffer.getvalue().rstrip("\n")


def run() -> dict:
    os.chdir(ROOT)  # the page code opens data/fernhill/... from the repo root
    help_center = load_help_center()
    seed = [c for c in load_cases() if c["source"] != "generated"]
    drafts = generate(help_center)
    known = [c["question"] for c in seed]
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langchain-openai": version("langchain-openai"),
            "langchain-core": version("langchain-core"),
            "model": model("chat").id,
        },
        "first_attempt": FIRST_ATTEMPT,
        "seed_cases": len(seed),
        "uncovered_before": [line.split(":")[0] for line in uncovered(seed, help_center)],
        "made_up_checks": printed(check_made_up, made_up_drafts(), help_center, seed),
        "drafts": [
            {**d.model_dump(), "problems": check_draft(d, help_center, known)} for d in drafts
        ],
        "draft_checks": printed(check_drafts, drafts, help_center, seed),
    }


if __name__ == "__main__":
    load_env()
    result = run()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {OUT}")
