from types import SimpleNamespace

from snippets.foundations.reasoning import (
    PRODUCT,
    capped_call,
    product_at_low,
    product_at_none,
)


class FakeClient:
    """Records every request body and replies with a fixed text and usage."""

    def __init__(self, reply="ok", reasoning_tokens=7):
        self.reply = reply
        self.reasoning_tokens = reasoning_tokens
        self.bodies = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **body):
        self.bodies.append(body)
        usage = SimpleNamespace(
            output_tokens=self.reasoning_tokens + 1,
            output_tokens_details=SimpleNamespace(reasoning_tokens=self.reasoning_tokens),
        )
        return SimpleNamespace(
            output_text=self.reply,
            usage=usage,
            status="incomplete",
            incomplete_details=SimpleNamespace(reason="max_output_tokens"),
        )


def test_the_product_in_the_prompts_is_the_real_one():
    assert PRODUCT == 1440297271
    client = FakeClient()
    product_at_none(client)
    assert str(48713) in client.bodies[0]["input"] and str(29567) in client.bodies[0]["input"]


def test_the_two_product_calls_differ_only_in_effort():
    client = FakeClient()
    product_at_none(client)
    product_at_low(client)
    none, low = client.bodies
    assert none["reasoning"] == {"effort": "none"}
    assert low["reasoning"] == {"effort": "low"}
    assert none["input"] == low["input"]
    assert none["store"] is False and low["store"] is False


def test_the_capped_call_limits_output_tokens_and_asks_for_effort():
    client = FakeClient()
    capped_call(client)
    (body,) = client.bodies
    assert body["max_output_tokens"] == 60
    assert body["reasoning"] == {"effort": "high"}
