from types import SimpleNamespace

from experiments.foundations.conversation_growth import QUESTIONS, run
from snippets.foundations.tokens import cost, enc, input_per_call, tokens


def test_pieces_join_back_into_the_text():
    text = "Hi, my order number is 4471."
    ids, pieces = tokens(text)
    assert len(ids) == len(pieces)
    assert "".join(pieces) == text


def test_cost_uses_prices_per_million_tokens():
    usage = SimpleNamespace(input_tokens=2_000_000, output_tokens=500_000)
    assert cost(usage, input_price=1.0, output_price=4.0) == 4.0


def n(text):
    return len(enc.encode(text))


def test_each_call_counts_everything_sent_before_it():
    chat = [
        {"role": "system", "content": "Be brief."},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello!"},
        {"role": "user", "content": "Bye"},
    ]
    first = n("Be brief.") + n("Hi")
    assert input_per_call(chat) == [first, first + n("Hello!") + n("Bye")]


class FakeClient:
    def __init__(self):
        self.inputs = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, model, input, store):
        self.inputs.append(list(input))
        return SimpleNamespace(
            output_text="ok",
            usage=SimpleNamespace(
                input_tokens=10 * len(self.inputs),
                output_tokens=3,
                output_tokens_details=SimpleNamespace(reasoning_tokens=0),
            ),
        )


def test_growth_run_resends_history_and_totals_usage():
    client = FakeClient()
    result = run(client)
    assert result["turns"] == len(QUESTIONS)
    assert len(client.inputs[-1]) == 2 * len(QUESTIONS)  # system + every turn so far
    assert result["total_input"] == sum(10 * i for i in range(1, len(QUESTIONS) + 1))
    counted = [c["counted_input_tokens"] for c in result["calls"]]
    assert counted == sorted(counted)
