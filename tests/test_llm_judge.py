import json

import snippets.foundations.llm_judge as page
from experiments.foundations.golden_set_cases import CASES
from experiments.foundations.llm_judge_labels import LABELS
from grounded.config import ROOT
from snippets.foundations.llm_judge import (
    Verdict,
    compare,
    help_center,
    judge,
    judge_against_help_center,
    overlap_score,
    substring_score,
)

GIFT = {
    "question": "Do gift cards expire?",
    "expected": "never expire",
    "support": "gift cards never expire",
    "source": "generated",
}
FALLBACK = {
    "question": "Do you offer a student discount?",
    "expected": "Not present in the help center",
    "support": None,
    "source": "guess",
}


class StandInModel:
    """Stands in for ChatOpenAI: records what the judge sends, returns a fixed verdict."""

    sent = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs

    def with_structured_output(self, schema):
        assert schema is Verdict
        return self

    def invoke(self, messages):
        StandInModel.sent = messages
        return Verdict(reason="stand-in", verdict="pass")


def test_substring_fails_a_correct_paraphrase():
    assert not substring_score(GIFT, "No, they don't expire.")
    assert substring_score(GIFT, "Gift cards never expire.")


def test_substring_ignores_case():
    assert substring_score(GIFT, "Gift cards NEVER EXPIRE.")


def test_overlap_passes_the_paraphrase_the_substring_check_fails():
    assert overlap_score(GIFT, "No, they don't expire.")


def test_overlap_also_passes_a_reply_that_says_the_opposite():
    assert overlap_score(GIFT, "They expire after a year.")


def test_overlap_fails_a_reply_that_shares_no_words_with_the_fact():
    assert not overlap_score(GIFT, "Yes, you can spend them in store.")


def test_the_two_code_scorers_agree_on_an_exact_fallback():
    reply = "Not present in the help center."
    assert substring_score(FALLBACK, reply)
    assert overlap_score(FALLBACK, reply)


def test_judge_sends_the_question_the_fact_and_the_reply(monkeypatch):
    monkeypatch.setattr(page, "ChatOpenAI", StandInModel)
    verdict = judge(GIFT, "No, they don't expire.")
    assert verdict == Verdict(reason="stand-in", verdict="pass")
    system, human = StandInModel.sent
    assert "Not present in the help center" in system.content
    assert "Do gift cards expire?" in human.content
    assert "never expire" in human.content
    assert "No, they don't expire." in human.content
    assert help_center not in human.content


def test_the_second_judge_also_sends_the_help_center(monkeypatch):
    monkeypatch.setattr(page, "ChatOpenAI", StandInModel)
    judge_against_help_center(GIFT, "No, they don't expire.", help_center)
    system, human = StandInModel.sent
    assert help_center in human.content
    assert "states anything the help center does not say" in system.content


def test_both_judges_use_the_judge_model_not_the_assistant_model(monkeypatch):
    seen = []

    class Recording(StandInModel):
        def __init__(self, **kwargs):
            seen.append(kwargs["model"])
            super().__init__(**kwargs)

    monkeypatch.setattr(page, "ChatOpenAI", Recording)
    judge(GIFT, "x")
    judge_against_help_center(GIFT, "x", help_center)
    assert seen == ["gpt-6.1-terra", "gpt-6.1-terra"]


def test_verdict_rejects_anything_but_pass_or_fail():
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Verdict(reason="x", verdict="maybe")


def test_compare_splits_disagreements_into_false_fails_and_false_passes():
    cases = [{"question": q} for q in ("a", "b", "c", "d")]
    scores = [True, False, True, False]
    labels = [True, True, False, False]
    assert compare(cases, scores, labels) == (["b"], ["c"])


# The recorded run: replies, labels and scores that the page quotes.
RESULTS = ROOT / "experiments" / "results" / "foundations"


def recorded():
    return json.loads((RESULTS / "llm_judge.json").read_text())


def test_every_golden_set_case_has_exactly_one_label():
    assert [c["question"] for c in CASES] == list(LABELS)
    assert len(LABELS) == 22


def test_two_replies_are_labeled_fail_and_the_rest_pass():
    failed = [q for q, (ok, _) in LABELS.items() if not ok]
    assert len(failed) == 2
    assert all(reason for _, reason in LABELS.values())


def test_the_recorded_rows_follow_the_case_order_and_the_labels():
    rows = recorded()["rows"]
    assert [r["question"] for r in rows] == [c["question"] for c in CASES]
    assert [r["label"] for r in rows] == [LABELS[c["question"]][0] for c in CASES]


def test_the_recorded_code_scores_are_what_the_code_gives_today():
    for row, case in zip(recorded()["rows"], CASES):
        assert row["substring"] == substring_score(case, row["reply"]), case["question"]
        assert row["overlap"] == overlap_score(case, row["reply"]), case["question"]


def test_the_summary_counts_match_the_rows():
    out = recorded()
    for name, summary in out["summary"].items():
        got = [r[name] for r in out["rows"]]
        labels = [r["label"] for r in out["rows"]]
        false_fails, false_passes = compare(CASES, got, labels)
        assert summary["false_fails"] == false_fails, name
        assert summary["false_passes"] == false_passes, name
        assert summary["agree"] == out["total"] - len(false_fails) - len(false_passes), name


def test_the_replies_file_and_the_score_file_hold_the_same_replies():
    replies = json.loads((RESULTS / "llm_judge_replies.json").read_text())["replies"]
    assert [r["reply"] for r in replies] == [r["reply"] for r in recorded()["rows"]]


def test_the_substring_check_fails_every_correct_refusal_the_page_mentions():
    refusals = [r for r in recorded()["rows"] if r["expected"] == "Not present in the help center"]
    assert len(refusals) == 7
    assert all(r["label"] and not r["substring"] for r in refusals)


def test_the_page_claims_hold_in_the_recorded_summary():
    summary = recorded()["summary"]
    passes = sum(r["label"] for r in recorded()["rows"])
    assert passes == 20
    # the first judge passes both replies we failed; the second catches both
    assert len(summary["judge_v1"]["false_passes"]) == 2
    assert summary["judge_v1"]["false_fails"] == []
    assert summary["judge_v2"]["false_passes"] == []
    assert len(summary["judge_v2"]["false_fails"]) == 3
