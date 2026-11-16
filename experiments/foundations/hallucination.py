"""Record the example outputs on the hallucination page.

Not an experiment: a handful of calls whose outputs the page quotes. Each one uses the
function the page shows, so the quoted answer comes from the code on the page. Writes
experiments/results/foundations/hallucination.json with the run date and versions.

Run: uv run python -m experiments.foundations.hallucination
Needs OPENAI_API_KEY. Makes about 9 small calls.
"""

import json
from datetime import date
from importlib.metadata import version

from openai import OpenAI

from grounded.config import ROOT, load_env
from grounded.data import load_questions
from grounded.models import model
from snippets.foundations.hallucination import (
    QUESTION,
    ask_again,
    careful_calls,
    closed_book_call,
    grounded_call,
)

OUT = ROOT / "experiments" / "results" / "foundations" / "hallucination.json"

CUTOFF_PROMPT = "Who won the most recent men's FIFA World Cup? One sentence."


def gold_for(question: str) -> str:
    return next(q["answer"] for q in load_questions() if q["question"] == question)


def run(client) -> dict:
    chat_model = model("chat").id
    feedback_question = "What is the goal of Feedback Loop Inc. and who founded it?"
    closed = closed_book_call(client)
    circular, feedback = careful_calls(client, QUESTION)
    return {
        "run_date": date.today().isoformat(),
        "versions": {"openai": version("openai"), "model": chat_model},
        "question": QUESTION,
        "gold": gold_for(QUESTION),
        "closed": closed.output_text,
        "repeat": ask_again(client, QUESTION),
        "careful": {"circular": circular, "feedback": feedback},
        "feedback_question": feedback_question,
        "feedback_gold": gold_for(feedback_question),
        "grounded": grounded_call(client, QUESTION).output_text,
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
