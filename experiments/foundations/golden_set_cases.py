"""Summarize the reviewed Fernhill case file for the golden-set page.

No model call. Reads data/fernhill/cases.jsonl and the recorded drafts in
experiments/results/foundations/golden_set.json, and writes
experiments/results/foundations/golden_set_cases.json with the review decisions, the
final counts and the cases. The decisions below are the author's calls on each of the
20 drafts, made by reading them; the counts are computed from them and from the file.

Run: uv run python -m experiments.foundations.golden_set_cases
"""

import json
import os
from collections import Counter
from datetime import date

from grounded.config import ROOT
from snippets.foundations.golden_set import load_cases, load_help_center, uncovered

RESULTS = ROOT / "experiments" / "results" / "foundations"

# One entry per draft, in the order the model returned them: (call, reason).
REPEAT = "repeats a case we already have"
DECISIONS = [
    ("drop", REPEAT),  # 1 return window
    ("drop", REPEAT),  # 2 refund
    ("drop", REPEAT),  # 3 exchange
    ("drop", "same question as an existing case"),  # 4 standard shipping
    ("drop", REPEAT),  # 5 tracking link
    ("drop", REPEAT),  # 6 delivered but missing
    ("drop", REPEAT),  # 7 damaged
    ("keep", "covers Order changes, which had no case"),  # 8
    ("drop", REPEAT),  # 9 pickup
    ("drop", REPEAT),  # 10 PayPal
    ("keep", "covers Gift cards, which had no case"),  # 11
    ("drop", REPEAT),  # 12 tent warranty
    ("drop", REPEAT),  # 13 care
    ("drop", REPEAT),  # 14 support hours
    ("fix", "the help center does answer it: tags must be attached"),  # 15
    ("drop", REPEAT),  # 16 return shipping
    ("drop", "a looser version of the Australia case"),  # 17
    ("fix", "\"where\" could be answered \"Boston\"; asking for the street address is clearly absent"),  # 18
    ("keep", "the help center says nothing about splitting payment"),  # 19
    ("drop", "ambiguous: the help center says only manufacturing defects"),  # 20
]


# Drafts whose wording I changed when I kept them: draft question -> case question.
REWORDED = {
    "Where is your Boston store located?": "What is the street address of your Boston store?",
}


def run() -> dict:
    os.chdir(ROOT)
    drafts = json.loads((RESULTS / "golden_set.json").read_text())["drafts"]
    assert len(drafts) == len(DECISIONS)
    cases = load_cases()
    generated = {c["question"] for c in cases if c["source"] == "generated"}
    kept = {
        REWORDED.get(d["question"], d["question"])
        for d, (call, _) in zip(drafts, DECISIONS)
        if call != "drop"
    }
    assert generated == kept, generated ^ kept
    return {
        "run_date": date.today().isoformat(),
        "decisions": [
            {"question": d["question"], "call": call, "reason": reason, "flagged_by_code": bool(d["problems"])}
            for d, (call, reason) in zip(drafts, DECISIONS)
        ],
        "calls": dict(Counter(call for call, _ in DECISIONS)),
        "total": len(cases),
        "by_source": dict(Counter(c["source"] for c in cases)),
        "answerable": sum(c["support"] is not None for c in cases),
        "unanswerable": sum(c["support"] is None for c in cases),
        "uncovered_after": uncovered(cases, load_help_center()),
        "cases": cases,
    }


if __name__ == "__main__":
    out = RESULTS / "golden_set_cases.json"
    out.write_text(json.dumps(run(), indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {out}")
