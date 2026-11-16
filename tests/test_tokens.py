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
