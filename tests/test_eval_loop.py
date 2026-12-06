from snippets.foundations.eval_loop import AFTER, BEFORE, cases, compare, run_eval


def test_every_case_has_a_reply_before_and_after():
    questions = {question for question, _ in cases}
    assert len(cases) == 6
    assert set(BEFORE) == questions
    assert set(AFTER) == questions


def test_run_eval_returns_the_questions_whose_reply_misses_the_expected_text():
    cases_ = [("a?", "yes"), ("b?", "no")]
    replies = {"a?": "Yes, of course.", "b?": "Maybe."}
    assert run_eval(replies.__getitem__, cases_) == ["b?"]


def test_the_comparison_prints_five_then_three(capsys):
    compare()
    assert capsys.readouterr().out.splitlines() == ["5", "3"]


def test_the_verdicts_match_the_table_on_the_page():
    before, after = compare()
    verdicts = [
        (question not in before, question not in after) for question, _ in cases
    ]
    assert verdicts == [
        (False, True),  # the tent question: fixed
        (True, True),  # standard shipping
        (True, True),  # refund
        (True, False),  # price-match: broken
        (True, False),  # student discount: broken
        (True, False),  # Australia: broken
    ]
