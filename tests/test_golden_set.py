import json

import pytest

from grounded.config import ROOT
from snippets.foundations.golden_set import (
    Draft,
    check_draft,
    load_cases,
    load_help_center,
    made_up_drafts,
    run_eval,
    uncovered,
)
from snippets.foundations.golden_set import (
    cases as record_example,
)

FALLBACK = "Not present in the help center"


@pytest.fixture(autouse=True)
def from_repo_root(monkeypatch):
    monkeypatch.chdir(ROOT)  # the page code opens data/fernhill/... from the repo root


def test_the_help_center_still_holds_the_six_lines_from_the_last_lesson():
    lines = load_help_center().splitlines()
    for line in (
        "Returns: items can be returned within 30 days of delivery, unworn, with tags attached.",
        "Refunds: money goes back to the original payment method within 5 business days of us receiving the return.",
        "Shipping: standard shipping takes 3 to 5 business days. Express takes 1 to 2 business days.",
        "Order changes: you can change an order within 1 hour of placing it.",
        "Gift cards: gift cards never expire.",
        "Support: weekdays, 9 to 5 Eastern.",
    ):
        assert line in lines


def test_every_answerable_case_points_to_text_in_the_help_center_that_holds_its_expected_answer():
    help_center = load_help_center()
    for case in load_cases():
        if case["support"] is not None:
            assert case["support"] in help_center, case["question"]
            assert case["expected"].lower() in case["support"].lower(), case["question"]


def test_every_unanswerable_case_expects_the_fallback_and_has_no_support():
    for case in load_cases():
        if case["support"] is None:
            assert case["expected"] == FALLBACK, case["question"]


def test_no_two_cases_ask_the_same_question():
    questions = [case["question"].lower() for case in load_cases()]
    assert len(questions) == len(set(questions))


def test_every_case_names_a_known_source():
    assert {c["source"] for c in load_cases()} <= {"guess", "failure", "ticket", "generated"}


def test_cases_have_exactly_the_four_fields_the_page_shows():
    for case in load_cases():
        assert set(case) == {"question", "expected", "support", "source"}
    assert [set(c) for c in record_example] == [set(load_cases()[0])] * 2


def test_the_record_example_matches_the_case_file():
    in_file = {c["question"]: c for c in load_cases()}
    for case in record_example:
        assert in_file[case["question"]] == case


def test_the_final_set_covers_every_help_center_line():
    assert uncovered(load_cases(), load_help_center()) == []


def test_the_tickets_and_failures_leave_gift_cards_and_order_changes_uncovered():
    help_center = load_help_center()
    before_generation = [c for c in load_cases() if c["source"] != "generated"]
    assert [line.split(":")[0] for line in uncovered(before_generation, help_center)] == [
        "Order changes",
        "Gift cards",
    ]


def test_the_case_file_is_valid_json_lines_with_no_blank_lines():
    text = (ROOT / "data" / "fernhill" / "cases.jsonl").read_text()
    assert all(json.loads(line) for line in text.splitlines())


def test_check_draft_accepts_a_sound_draft():
    help_center = load_help_center()
    draft = Draft(question="Do gift cards expire?", expected="never expire", support="gift cards never expire")
    assert check_draft(draft, help_center, []) == []


def test_check_draft_flags_support_that_is_not_in_the_help_center():
    help_center = load_help_center()
    draft = Draft(question="Ship to Canada?", expected="yes", support="we ship to Canada and Mexico")
    assert check_draft(draft, help_center, []) == ["support is not in the help center"]


def test_check_draft_flags_an_expected_answer_with_no_support():
    help_center = load_help_center()
    draft = Draft(question="Express speed?", expected="1 to 2 business days", support=None)
    assert check_draft(draft, help_center, []) == ["an expected answer, but no support"]


def test_check_draft_flags_an_expected_fact_missing_from_its_support():
    help_center = load_help_center()
    draft = Draft(question="Return window?", expected="yes", support="returned within 30 days of delivery")
    assert check_draft(draft, help_center, []) == ["expected is not in support"]


def test_check_draft_flags_a_duplicate_ignoring_case():
    help_center = load_help_center()
    draft = Draft(question="DO YOU SHIP TO AUSTRALIA?", expected=FALLBACK, support=None)
    assert check_draft(draft, help_center, ["Do you ship to Australia?"]) == ["duplicate question"]


def test_the_code_catches_two_of_the_four_made_up_drafts_and_a_person_must_catch_the_rest():
    help_center = load_help_center()
    verdicts = [check_draft(d, help_center, []) for d in made_up_drafts()]
    assert [bool(v) for v in verdicts] == [True, True, False, False]


def test_run_eval_reads_the_question_and_expected_fields():
    cases = [
        {"question": "a?", "expected": "yes", "support": None, "source": "guess"},
        {"question": "b?", "expected": "no", "support": None, "source": "guess"},
    ]
    replies = {"a?": "Yes, of course.", "b?": "Maybe."}
    assert run_eval(replies.__getitem__, cases) == ["b?"]


def test_the_page_numbers_match_the_case_file():
    summary = json.loads((ROOT / "experiments/results/foundations/golden_set_cases.json").read_text())
    cases = load_cases()
    assert summary["cases"] == cases
    assert (summary["total"], summary["answerable"], summary["unanswerable"]) == (22, 15, 7)
    assert summary["uncovered_after"] == []
