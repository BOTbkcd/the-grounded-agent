"""Summarize the reviewed Fernhill case file for the golden-set page.

No model call. Holds the reviewed cases (CASES) and reads the recorded drafts in
experiments/results/foundations/golden_set.json, and writes
experiments/results/foundations/golden_set_cases.json with the review decisions, the
final counts and the cases. The decisions below are the author's calls on each of the
20 drafts, made by reading them; the counts are computed from them and from CASES.

Run: uv run python -m experiments.foundations.golden_set_cases
"""

import json
from collections import Counter
from datetime import date

from grounded.config import ROOT

RESULTS = ROOT / "experiments" / "results" / "foundations"

# The reviewed golden set, in the order it was built: guesses and failures from the last
# lesson, then the ticket cases, then the five kept from the drafts. The page shows them from
# the results file this script writes.
CASES = [
    {
        "question": "How long does standard shipping take?",
        "expected": "3 to 5 business days",
        "support": "standard shipping takes 3 to 5 business days",
        "source": "guess",
    },
    {
        "question": "When will I get my refund?",
        "expected": "5 business days",
        "support": "within 5 business days of us receiving the return",
        "source": "guess",
    },
    {
        "question": "Do you price-match other stores?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "guess",
    },
    {
        "question": "Do you offer a student discount?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "guess",
    },
    {
        "question": "Do you ship to Australia?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "guess",
    },
    {
        "question": "Can I send back the tent I ordered 3 weeks ago?",
        "expected": "30 days",
        "support": "returned within 30 days of delivery",
        "source": "failure",
    },
    {
        "question": "Is return shipping free?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "failure",
    },
    {
        "question": "ordered the tent 3 wks ago, wrong size. can i swap it for a bigger one?",
        "expected": "30 days",
        "support": "swap an item for another size or color within 30 days of delivery",
        "source": "ticket",
    },
    {
        "question": "tracking says delivered but theres nothing on my porch",
        "expected": "7 days",
        "support": "contact us within 7 days",
        "source": "ticket",
    },
    {
        "question": "jacket arrived with a ripped seam, what do i do",
        "expected": "photo",
        "support": "send us a photo within 14 days of delivery",
        "source": "ticket",
    },
    {
        "question": "do you take paypal",
        "expected": "PayPal",
        "support": "we accept Visa, Mastercard, American Express and PayPal",
        "source": "ticket",
    },
    {
        "question": "never got a tracking number for my order",
        "expected": "when your order ships",
        "support": "a tracking link is emailed when your order ships",
        "source": "ticket",
    },
    {
        "question": "can i just pick up my order at the store?",
        "expected": "2 hours",
        "support": "ready 2 hours after you place an order",
        "source": "ticket",
    },
    {
        "question": "how do i wash my rain jacket",
        "expected": "30 degrees",
        "support": "wash waterproof jackets at 30 degrees with a technical detergent",
        "source": "ticket",
    },
    {
        "question": "is the sleeping bag under warranty",
        "expected": "2-year",
        "support": "carry a 2-year warranty against manufacturing defects",
        "source": "ticket",
    },
    {
        "question": "is anyone there on friday afternoon",
        "expected": "9 to 5",
        "support": "weekdays, 9 to 5 Eastern",
        "source": "ticket",
    },
    {
        "question": "do you do gift wrapping",
        "expected": "Not present in the help center",
        "support": None,
        "source": "ticket",
    },
    {
        "question": "How long do I have to change my order?",
        "expected": "within 1 hour",
        "support": "you can change an order within 1 hour of placing it",
        "source": "generated",
    },
    {
        "question": "Do gift cards expire?",
        "expected": "never expire",
        "support": "gift cards never expire",
        "source": "generated",
    },
    {
        "question": "Can I return an item without its tags?",
        "expected": "tags attached",
        "support": "unworn, with tags attached",
        "source": "generated",
    },
    {
        "question": "What is the street address of your Boston store?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "generated",
    },
    {
        "question": "Can I use two payment methods on one order?",
        "expected": "Not present in the help center",
        "support": None,
        "source": "generated",
    },
]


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
    (
        "fix",
        '"where" could be answered "Boston"; asking for the street address is clearly absent',
    ),  # 18
    ("keep", "the help center says nothing about splitting payment"),  # 19
    ("drop", "ambiguous: the help center says only manufacturing defects"),  # 20
]


# Drafts whose wording I changed when I kept them: draft question -> case question.
REWORDED = {
    "Where is your Boston store located?": "What is the street address of your Boston store?",
}


def run() -> dict:
    drafts = json.loads((RESULTS / "golden_set.json").read_text())["drafts"]
    assert len(drafts) == len(DECISIONS)
    cases = CASES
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
            {
                "question": d["question"],
                "call": call,
                "reason": reason,
                "flagged_by_code": bool(d["problems"]),
            }
            for d, (call, reason) in zip(drafts, DECISIONS)
        ],
        "calls": dict(Counter(call for call, _ in DECISIONS)),
        "total": len(cases),
        "by_source": dict(Counter(c["source"] for c in cases)),
        "answerable": sum(c["support"] is not None for c in cases),
        "unanswerable": sum(c["support"] is None for c in cases),
        "cases": cases,
    }


if __name__ == "__main__":
    out = RESULTS / "golden_set_cases.json"
    out.write_text(json.dumps(run(), indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {out}")
