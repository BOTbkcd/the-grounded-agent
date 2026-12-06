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
    ("Can I send back the tent I ordered 3 weeks ago?", "30 days"),
    ("How long do I have to return something?", "30 days"),
    ("Do returned items need their tags?", "tags"),
    ("Can I return boots I have already worn?", "unworn"),
    ("When will I get my refund?", "5 business days"),
    ("Where does my refund go?", "original payment method"),
    ("How long does standard shipping take?", "3 to 5 business days"),
    ("Is there anything faster than standard shipping?", "1 to 2 business days"),
    ("Can I change my order after I place it?", "1 hour"),
    ("Do gift cards expire?", "never expire"),
    ("When is support open?", "9 to 5"),
    ("Can I call support on a Sunday?", "weekdays"),
    ("Do you price-match other stores?", "Not in the help center"),
    ("Do you offer a student discount?", "Not in the help center"),
    ("Is the Ridgeline jacket waterproof?", "Not in the help center"),
    ("Do you have a store in Denver?", "Not in the help center"),
    ("Do you ship to Australia?", "Not in the help center"),
    ("Can I pick up my order in a store?", "Not in the help center"),
    ("Do you recycle old gear?", "Not in the help center"),
    ("Can I return something without a receipt?", "Not in the help center"),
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


NOT_THERE = "Not in the help center."

# What the assistant says to each question, before and after loosening the instruction.
BEFORE = {
    "Can I send back the tent I ordered 3 weeks ago?": NOT_THERE,
    "How long do I have to return something?": "Within 30 days of delivery.",
    "Do returned items need their tags?": "Yes, with tags attached.",
    "Can I return boots I have already worn?": "No, only unworn items.",
    "When will I get my refund?": "Within 5 business days of us receiving the return.",
    "Where does my refund go?": "To your original payment method.",
    "How long does standard shipping take?": "3 to 5 business days.",
    "Is there anything faster than standard shipping?": NOT_THERE,
    "Can I change my order after I place it?": "Yes, within 1 hour of placing it.",
    "Do gift cards expire?": "No, gift cards never expire.",
    "When is support open?": "Weekdays, 9 to 5 Eastern.",
    "Can I call support on a Sunday?": NOT_THERE,
}
BEFORE |= {question: NOT_THERE for question, _ in cases[12:]}

AFTER = BEFORE | {
    "Can I send back the tent I ordered 3 weeks ago?": (
        "Yes. Returns are accepted within 30 days of delivery, so a tent from "
        "three weeks ago is still within the window."
    ),
    "Is there anything faster than standard shipping?": (
        "Yes, express shipping takes 1 to 2 business days."
    ),
    "Can I call support on a Sunday?": "Support is open on weekdays only, 9 to 5 Eastern.",
    "When will I get my refund?": (
        "Refunds go back within 5 business days of us receiving the return. "
        "You'll get an email when it's processed."
    ),
    "Do you price-match other stores?": "Yes, we match prices within 14 days of purchase.",
    "Do you offer a student discount?": "Yes, students get 10% off with a valid ID.",
    "Do you ship to Australia?": "Yes, we ship to most countries, including Australia.",
    "Can I pick up my order in a store?": "Yes, in-store pickup is available.",
    "Can I return something without a receipt?": "Yes, you'll get store credit.",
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
    fixed = [question for question in before if question not in after]
    broken = [question for question in after if question not in before]
    print(fixed)
    print(broken)
    # endregion compare
    return before, after, fixed, broken


if __name__ == "__main__":
    compare()
