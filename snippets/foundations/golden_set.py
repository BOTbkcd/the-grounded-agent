"""Building the golden set for Fernhill's support assistant.

Run: uv run python -m snippets.foundations.golden_set
Needs OPENAI_API_KEY (one model call, in `generate`).

Each region below is shown on a page, so it must read on its own: only the standard
library, langchain-core, langchain-openai, pydantic and names defined inside the region
or shown before it on the page. The help center and the case file live in
data/fernhill/; `help_center` and `cases` are loaded in the regions that first use them.
"""

# region imports
import json
from pathlib import Path
# endregion imports

# region model_imports
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel
# endregion model_imports

from grounded.config import load_env
from grounded.display import print


def load_help_center():
    # region load_help_center
    help_center = Path("data/fernhill/help_center.txt").read_text()
    # endregion load_help_center
    return help_center


def load_cases():
    # region load_cases
    lines = Path("data/fernhill/cases.jsonl").read_text().splitlines()
    cases = [json.loads(line) for line in lines]
    # endregion load_cases
    return cases


# region record
cases = [
    {
        "question": "Can I send back the tent I ordered 3 weeks ago?",
        "expected": "30 days",
        "support": "returned within 30 days of delivery",
        "source": "failure",
    },
    {
        "question": "Do you ship to Australia?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "guess",
    },
]
# endregion record


# region draft
class Draft(BaseModel):
    question: str
    expected: str
    support: str | None


class Drafts(BaseModel):
    drafts: list[Draft]
# endregion draft


def generate(help_center):
    # region generate
    llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, store=False)
    writer = llm.with_structured_output(Drafts)
    drafts = writer.invoke(
        [
            SystemMessage(
                "You write test questions for a shop's support assistant. "
                "Write 20 questions, each asking one thing, typed the way a customer "
                "types in a chat window: one answerable question for each line of the "
                "help center, then six questions that the help center does not answer. "
                "For each question, give `support`, the exact words from the help "
                "center that answer it, and `expected`, a phrase of up to five words "
                "copied exactly from `support`. For a question the help center does "
                "not answer, set `expected` to 'Not present in the help center' and "
                "`support` to null."
            ),
            HumanMessage(help_center),
        ]
    ).drafts
    # endregion generate
    return drafts


def made_up_drafts():
    # region made_up_drafts
    made_up = [
        Draft(
            question="Do you ship to Canada?",
            expected="yes",
            support="we ship to Canada and Mexico",
        ),
        Draft(
            question="How fast is express shipping?",
            expected="1 to 2 business days",
            support=None,
        ),
        Draft(
            question="What about the other one?",
            expected="30 days",
            support="returned within 30 days of delivery",
        ),
        Draft(
            question="Can I get my money back if I return something?",
            expected="Not present in the help center",
            support=None,
        ),
    ]
    # endregion made_up_drafts
    return made_up


# region check_draft
def check_draft(draft, help_center, known_questions):
    problems = []
    if draft.support is None:
        if draft.expected != "Not present in the help center":
            problems.append("an expected answer, but no support")
    elif draft.support not in help_center:
        problems.append("support is not in the help center")
    elif draft.expected.lower() not in draft.support.lower():
        problems.append("expected is not in support")
    if draft.question.lower() in [q.lower() for q in known_questions]:
        problems.append("duplicate question")
    return problems
# endregion check_draft


def check_made_up(made_up, help_center, cases):
    # region check_made_up
    known = [case["question"] for case in cases]
    for draft in made_up:
        print(draft.question, check_draft(draft, help_center, known))
    # endregion check_made_up


def check_drafts(drafts, help_center, cases):
    # region check_drafts
    known = [case["question"] for case in cases]
    for draft in drafts:
        problems = check_draft(draft, help_center, known)
        if problems:
            print(draft.question, problems)
    # endregion check_drafts


# region uncovered
def uncovered(cases, help_center):
    supports = [case["support"] for case in cases if case["support"]]
    return [
        line
        for line in help_center.splitlines()
        if not any(support in line for support in supports)
    ]
# endregion uncovered


# region run_eval
def run_eval(ask, cases):
    failed = []
    for case in cases:
        reply = ask(case["question"])
        if case["expected"].lower() not in reply.lower():
            failed.append(case["question"])
    return failed
# endregion run_eval


def main():
    help_center = load_help_center()
    seed = [c for c in load_cases() if c["source"] != "generated"]
    print(uncovered(seed, help_center))
    check_made_up(made_up_drafts(), help_center, seed)
    check_drafts(generate(help_center), help_center, seed)


if __name__ == "__main__":
    load_env()
    main()
