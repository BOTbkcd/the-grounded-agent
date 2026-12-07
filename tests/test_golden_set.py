import json

from experiments.foundations.golden_set_cases import CASES
from grounded.config import ROOT
from snippets.foundations.golden_set import (
    Draft,
    check_draft,
    help_center,
    made_up_drafts,
    run_eval,
)
from snippets.foundations.golden_set import cases as record_example

FALLBACK = "Not present in the help center"
RESULTS = ROOT / "experiments" / "results" / "foundations"


def load_cases():
    return json.loads((RESULTS / "golden_set_cases.json").read_text())["cases"]


def uncovered(cases):
    supports = [case["support"] for case in cases if case["support"]]
    return [
        line.split(":")[0]
        for line in help_center.splitlines()
        if not any(support in line for support in supports)
    ]


def test_the_help_center_still_holds_the_six_lines_from_the_last_lesson():
    lines = help_center.splitlines()
    assert len(lines) == 14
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


def test_the_record_example_matches_the_case_set():
    in_file = {c["question"]: c for c in load_cases()}
    for case in record_example:
        assert in_file[case["question"]] == case


def test_the_final_set_covers_every_help_center_line():
    assert uncovered(load_cases()) == []


def test_the_tickets_and_failures_leave_gift_cards_and_order_changes_uncovered():
    before_generation = [c for c in load_cases() if c["source"] != "generated"]
    assert uncovered(before_generation) == ["Order changes", "Gift cards"]


def test_check_draft_accepts_a_sound_draft():
    draft = Draft(question="Do gift cards expire?", expected="never expire", support="gift cards never expire")
    assert check_draft(draft, help_center) == []


def test_check_draft_flags_support_that_is_not_in_the_help_center():
    draft = Draft(question="Ship to Canada?", expected="yes", support="we ship to Canada and Mexico")
    assert check_draft(draft, help_center) == ["support is not in the help center"]


def test_check_draft_flags_an_expected_answer_with_no_support():
    draft = Draft(question="Express speed?", expected="1 to 2 business days", support=None)
    assert check_draft(draft, help_center) == ["an expected answer, but no support"]


def test_check_draft_flags_an_expected_fact_missing_from_its_support():
    draft = Draft(question="Return window?", expected="yes", support="returned within 30 days of delivery")
    assert check_draft(draft, help_center) == ["expected is not in support"]


def test_the_code_catches_two_of_the_four_made_up_drafts_and_a_person_must_catch_the_rest():
    verdicts = [check_draft(d, help_center) for d in made_up_drafts()]
    assert [bool(v) for v in verdicts] == [True, True, False, False]


def test_run_eval_reads_the_question_and_expected_fields():
    cases = [
        {"question": "a?", "expected": "yes", "support": None, "source": "guess"},
        {"question": "b?", "expected": "no", "support": None, "source": "guess"},
    ]
    replies = {"a?": "Yes, of course.", "b?": "Maybe."}
    assert run_eval(replies.__getitem__, cases) == ["b?"]


def test_the_results_file_holds_the_cases_the_script_defines():
    summary = json.loads((RESULTS / "golden_set_cases.json").read_text())
    assert summary["cases"] == CASES
    assert (summary["total"], summary["answerable"], summary["unanswerable"]) == (22, 15, 7)


def test_the_recorded_drafts_pass_the_checks_the_page_shows():
    recorded = json.loads((RESULTS / "golden_set.json").read_text())
    flagged = [d for d in recorded["drafts"] if check_draft(Draft(**{k: d[k] for k in ("question", "expected", "support")}), help_center)]
    assert len(flagged) == len([d for d in recorded["drafts"] if d["problems"]]) == 0
