from snippets.foundations.eval_loop import AFTER, BEFORE, cases, compare, run_eval


def test_every_case_has_a_reply_before_and_after():
    questions = {question for question, _ in cases}
    assert len(cases) == 20
    assert set(BEFORE) == questions
    assert set(AFTER) == questions


def test_run_eval_returns_the_questions_whose_reply_misses_the_expected_text():
    cases_ = [("a?", "yes"), ("b?", "no")]
    replies = {"a?": "Yes, of course.", "b?": "Maybe."}
    assert run_eval(replies.__getitem__, cases_) == ["b?"]


def test_the_comparison_shows_three_fixed_and_five_broken(capsys):
    before, after, fixed, broken = compare()
    assert len(cases) - len(before) == 17
    assert len(cases) - len(after) == 15
    assert len(fixed) == 3
    assert len(broken) == 5
    out = capsys.readouterr().out.splitlines()
    assert out[:2] == ["17", "15"]


def test_the_checked_cases_look_better_after():
    # The three cases the page reads by eye: all pass after the change.
    for question in (
        "Can I send back the tent I ordered 3 weeks ago?",
        "How long does standard shipping take?",
        "When will I get my refund?",
    ):
        expected = dict(cases)[question]
        assert expected.lower() in AFTER[question].lower()
