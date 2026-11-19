from types import SimpleNamespace

from snippets.foundations.tokens import cost, tokens


def test_pieces_join_back_into_the_text():
    text = "Hi, my order number is 4471."
    ids, pieces = tokens(text)
    assert len(ids) == len(pieces)
    assert "".join(pieces) == text


def test_cost_uses_prices_per_million_tokens():
    usage = SimpleNamespace(input_tokens=2_000_000, output_tokens=500_000)
    assert cost(usage, input_price=1.0, output_price=4.0) == 4.0


def test_the_usage_call_prints_input_output_and_reasoning_tokens(capsys):
    from snippets.foundations.tokens import ask

    usage = SimpleNamespace(
        input_tokens=31,
        output_tokens=120,
        output_tokens_details=SimpleNamespace(reasoning_tokens=96),
    )
    bodies = []

    def create(**body):
        bodies.append(body)
        return SimpleNamespace(usage=usage)

    client = SimpleNamespace(responses=SimpleNamespace(create=create))
    assert ask(client) is usage
    assert capsys.readouterr().out.splitlines() == [
        "input:     31",
        "output:    120",
        "reasoning: 96",
    ]
    assert bodies[0]["store"] is False
