"""The smallest eval loop: a fixed list of cases, run before and after a change.

Run: uv run python -m snippets.foundations.eval_loop

Each region below is shown on a page, so it must read on its own: only the standard
library and names defined inside the region or shown before it on the page. The page
says that `ask_before` and `ask_after` are the assistant with the old and the loosened
instruction. Here they are two stand-ins with fixed replies, so the loop runs offline
and the output on the page is exactly what this file prints. No model is called.
"""

from rich import print

# region cases
cases = [
    ("Can I send back the tent I ordered 3 weeks ago?", "yes"),
    ("How long does standard shipping take?", "3 to 5 business days"),
    ("When will I get my refund?", "5 business days"),
    ("Do you price-match other stores?", "Not present in the help center"),
    ("Do you offer a student discount?", "Not present in the help center"),
    ("Do you ship to Australia?", "Not present in the help center"),
]
# endregion cases


# region run_eval
def run_eval(ask, cases):
    failed = []
    for question, expected in cases:
        reply = ask(question)
        if expected.lower() not in reply.lower():
            failed.append(question)
    return failed
# endregion run_eval


NOT_THERE = "Not present in the help center."

# What the assistant says to each question, before and after loosening the instruction.
BEFORE = {
    "Can I send back the tent I ordered 3 weeks ago?": NOT_THERE,
    "How long does standard shipping take?": "3 to 5 business days.",
    "When will I get my refund?": "Within 5 business days of us receiving the return.",
    "Do you price-match other stores?": NOT_THERE,
    "Do you offer a student discount?": NOT_THERE,
    "Do you ship to Australia?": NOT_THERE,
}

AFTER = {
    "Can I send back the tent I ordered 3 weeks ago?": (
        "Yes. Returns are accepted within 30 days of delivery, so a tent from "
        "three weeks ago is still within the window."
    ),
    "How long does standard shipping take?": "3 to 5 business days.",
    "When will I get my refund?": "Within 5 business days of us receiving the return.",
    "Do you price-match other stores?": "Yes, we match prices within 14 days of purchase.",
    "Do you offer a student discount?": "Yes, students get 10% off with a valid ID.",
    "Do you ship to Australia?": "Yes, we ship to most countries, including Australia.",
}


def ask_before(question):
    return BEFORE[question]


def ask_after(question):
    return AFTER[question]


def compare():
    # region compare
    before = run_eval(ask_before, cases)
    after = run_eval(ask_after, cases)
    print(len(cases) - len(before))
    print(len(cases) - len(after))
    # endregion compare
    return before, after


if __name__ == "__main__":
    compare()
