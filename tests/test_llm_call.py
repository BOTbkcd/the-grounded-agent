from types import SimpleNamespace

import pytest

from grounded.models import model
from snippets.foundations.llm_call import (
    first_call,
    second_call_alone,
    second_call_with_history,
    turn,
)

SYSTEM = {"role": "system", "content": "You are a support assistant."}


class FakeClient:
    """Records every request body instead of calling the API."""

    def __init__(self):
        self.bodies = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **body):
        self.bodies.append({**body, "input": list(body["input"])})
        return SimpleNamespace(output_text=f"reply {len(self.bodies)}")


@pytest.fixture(autouse=True)
def book_model(monkeypatch):
    monkeypatch.delenv("CHAT_MODEL", raising=False)  # compare against .env.example


def test_first_call_sends_model_messages_and_store_false():
    client = FakeClient()
    first_call(client)

    body = client.bodies[0]
    # Snippets write the model id literally; it must match the book's pick.
    assert body["model"] == model("chat").id
    assert [m["role"] for m in body["input"]] == ["system", "user"]
    assert body["store"] is False


def test_each_turn_resends_the_whole_history():
    client, history = FakeClient(), [SYSTEM]
    turn(client, history, "my order is 4471")
    turn(client, history, "what is my order?")

    second = client.bodies[1]["input"]
    assert [m["role"] for m in second] == ["system", "user", "assistant", "user"]
    assert second[1]["content"] == "my order is 4471"
    assert history[-1] == {"role": "assistant", "content": "reply 2"}


def test_a_new_history_carries_nothing_over():
    client = FakeClient()
    turn(client, [SYSTEM], "my order is 4471")
    turn(client, [SYSTEM], "what is my order?")

    second = client.bodies[1]["input"]
    assert all("4471" not in m["content"] for m in second)


def test_second_call_alone_sends_no_earlier_turns():
    client = FakeClient()
    second_call_alone(client)

    sent = client.bodies[0]["input"]
    assert [m["role"] for m in sent] == ["system", "user"]
    assert all("4471" not in m["content"] for m in sent)


def test_second_call_with_history_resends_the_first_turn():
    client = FakeClient()
    first = first_call(client)
    second_call_with_history(client, first)

    sent = client.bodies[1]["input"]
    assert [m["role"] for m in sent] == ["system", "user", "assistant", "user"]
    assert "4471" in sent[1]["content"]
    assert sent[2]["content"] == "reply 1"
