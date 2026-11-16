from types import SimpleNamespace

from snippets.foundations.hallucination import (
    QUESTION,
    ask_again,
    careful_calls,
    closed_book_call,
    grounded_call,
)


class FakeClient:
    """Records every request body and replies with a fixed text."""

    def __init__(self, reply="ok"):
        self.reply = reply
        self.bodies = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **body):
        self.bodies.append(body)
        return SimpleNamespace(output_text=self.reply)


def test_the_closed_book_call_sends_only_the_question():
    client = FakeClient()
    closed_book_call(client)
    (message,) = client.bodies[0]["input"]
    assert message == {"role": "user", "content": QUESTION}
    assert client.bodies[0]["store"] is False


def test_ask_again_asks_the_same_question_three_times():
    client = FakeClient("a")
    assert ask_again(client, "Q?") == ["a"] * 3
    assert {b["input"][0]["content"] for b in client.bodies} == {"Q?"}


def test_the_careful_calls_add_one_instruction_to_each_question():
    client = FakeClient()
    careful_calls(client, QUESTION)
    for body in client.bodies:
        assert [m["role"] for m in body["input"]] == ["system", "user"]
    assert client.bodies[0]["input"][1]["content"] == QUESTION


def test_the_grounded_call_puts_the_real_document_in_the_prompt():
    client = FakeClient()
    grounded_call(client, QUESTION)
    prompt = client.bodies[0]["input"][-1]["content"]
    assert "ASOS" in prompt and QUESTION in prompt
