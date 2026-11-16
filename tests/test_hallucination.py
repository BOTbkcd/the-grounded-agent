from types import SimpleNamespace

from snippets.foundations.hallucination import (
    QUESTION,
    STATUS_QUESTION,
    ask_again,
    careful_calls,
    closed_book_call,
    document,
    grounded_calls,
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
    assert [b["input"][1]["content"] for b in client.bodies] == [QUESTION, STATUS_QUESTION]


def test_the_grounded_calls_put_the_document_in_the_prompt():
    client = FakeClient()
    grounded_calls(client, document, QUESTION, STATUS_QUESTION)
    for body, question in zip(client.bodies, [QUESTION, STATUS_QUESTION]):
        prompt = body["input"][-1]["content"]
        assert document in prompt and question in prompt


def test_the_document_holds_the_answers_the_page_expects():
    assert "240 requests per minute" in document
    assert "HTTP 503" in document
