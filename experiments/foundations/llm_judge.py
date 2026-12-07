"""Record the replies and scores quoted on the scoring-and-judging page.

Not an experiment: the assistant answers the 22 golden-set cases once, then the page's
scorers and judges grade those replies. Two stages, so the labels cannot be anchored by
any scorer:

1. `replies`: the assistant, with the loosened instruction from the eval-driven
   development page, answers the 22 cases. Writes llm_judge_replies.json. Then the
   author labels every reply (llm_judge_labels.py) before anything is scored.
2. `score`: both code scorers and both judges grade the recorded replies, and each is
   compared with the labels. Writes llm_judge.json with the run date and versions.

Run: uv run python -m experiments.foundations.llm_judge replies
     uv run python -m experiments.foundations.llm_judge score
Needs OPENAI_API_KEY. `replies` makes 22 model calls; `score` makes 44.
"""

import json
import sys
from datetime import date
from importlib.metadata import version

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from experiments.foundations.golden_set_cases import CASES
from grounded.config import ROOT, load_env
from grounded.models import model
from snippets.foundations.llm_judge import (
    compare,
    help_center,
    judge,
    judge_against_help_center,
    overlap_score,
    substring_score,
)

RESULTS = ROOT / "experiments" / "results" / "foundations"
REPLIES = RESULTS / "llm_judge_replies.json"
OUT = RESULTS / "llm_judge.json"

# The loosened instruction from the eval-driven development page.
INSTRUCTION = (
    "Answer using the help center below.\n"
    "If it isn't stated exactly, give your best answer."
)


def ask(question: str) -> str:
    llm = ChatOpenAI(model=model("chat").id, use_responses_api=True, store=False)
    reply = llm.invoke(
        [SystemMessage(f"{INSTRUCTION}\n\n{help_center}"), HumanMessage(question)]
    )
    return reply.text


def record_replies() -> dict:
    return {
        "run_date": date.today().isoformat(),
        "versions": {
            "langchain-openai": version("langchain-openai"),
            "langchain-core": version("langchain-core"),
            "assistant_model": model("chat").id,
        },
        "instruction": INSTRUCTION,
        "replies": [{"question": c["question"], "reply": ask(c["question"])} for c in CASES],
    }


def score(recorded: dict) -> dict:
    from experiments.foundations.llm_judge_labels import LABELS

    replies = [r["reply"] for r in recorded["replies"]]
    assert [r["question"] for r in recorded["replies"]] == [c["question"] for c in CASES]
    labels = [LABELS[c["question"]][0] for c in CASES]

    v1 = [judge(c, r) for c, r in zip(CASES, replies)]
    v2 = [judge_against_help_center(c, r, help_center) for c, r in zip(CASES, replies)]
    scores = {
        "substring": [substring_score(c, r) for c, r in zip(CASES, replies)],
        "overlap": [overlap_score(c, r) for c, r in zip(CASES, replies)],
        "judge_v1": [v.verdict == "pass" for v in v1],
        "judge_v2": [v.verdict == "pass" for v in v2],
    }
    summary = {}
    for name, got in scores.items():
        false_fails, false_passes = compare(CASES, got, labels)
        summary[name] = {
            "agree": len(CASES) - len(false_fails) - len(false_passes),
            "false_fails": false_fails,
            "false_passes": false_passes,
        }
    return {
        "run_date": date.today().isoformat(),
        "versions": {**recorded["versions"], "judge_model": model("judge").id},
        "total": len(CASES),
        "rows": [
            {
                "question": c["question"],
                "expected": c["expected"],
                "reply": r,
                "label": labels[i],
                "label_reason": LABELS[c["question"]][1],
                "substring": scores["substring"][i],
                "overlap": scores["overlap"][i],
                "judge_v1": scores["judge_v1"][i],
                "judge_v1_reason": v1[i].reason,
                "judge_v2": scores["judge_v2"][i],
                "judge_v2_reason": v2[i].reason,
            }
            for i, (c, r) in enumerate(zip(CASES, replies))
        ],
        "summary": summary,
    }


if __name__ == "__main__":
    load_env()
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    RESULTS.mkdir(parents=True, exist_ok=True)
    if stage == "replies":
        REPLIES.write_text(json.dumps(record_replies(), indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {REPLIES}")
    elif stage == "score":
        OUT.write_text(json.dumps(score(json.loads(REPLIES.read_text())), indent=2, ensure_ascii=False) + "\n")
        print(f"wrote {OUT}")
    else:
        sys.exit("usage: python -m experiments.foundations.llm_judge replies|score")
