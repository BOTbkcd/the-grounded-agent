import pytest
from langchain_core.messages import AIMessage

from grounded.models import model
from snippets.foundations.graph_state import (
    make_chat,
    make_intake_graph,
    make_model,
    messages_alone,
    notes_conflict,
    notes_joined,
    show_history,
    two_threads,
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("CHAT_MODEL", raising=False)  # compare against .env.example
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")  # building a client needs one


class FakeModel:
    """Replies with how many messages it was sent."""

    def __init__(self):
        self.sent = []

    def invoke(self, history):
        self.sent.append(list(history))
        return AIMessage(f"I was sent {len(history)} messages")


def test_the_book_model_is_built_for_the_responses_api_without_stored_state():
    llm = make_model()
    assert llm.model_name == model("chat").id
    assert llm.use_responses_api is True and llm.store is False


def test_two_nodes_writing_one_plain_key_in_the_same_step_is_an_error(capsys):
    notes_conflict()
    out = " ".join(capsys.readouterr().out.split())
    assert out.startswith(
        "At key 'notes': Can receive only one value per step. Use an Annotated key to handle multiple values."
    )


def test_a_reducer_joins_what_both_nodes_wrote(capsys):
    result = notes_joined()
    assert sorted(result["notes"]) == ["customer is upset", "mentions an order number"]
    assert capsys.readouterr().out.strip() == str(result["notes"])


def test_add_messages_adds_new_ids_and_replaces_a_known_one(capsys):
    history = messages_alone()
    lines = capsys.readouterr().out.splitlines()
    assert lines == ["2 Hello!", "2 Hello again!"]
    assert [m.id for m in history] == ["1", "2"]


def test_a_checkpoint_is_saved_before_and_after_every_step(capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "45")  # the width the recorded output uses
    show_history(make_intake_graph())
    out = capsys.readouterr().out
    assert out.count("'step'") == 4
    steps = [int(line.split(":")[1].strip(" ,")) for line in out.splitlines() if "'step'" in line]
    assert steps == [-1, 0, 1, 2]
    nexts = [line.split(":", 1)[1].strip(" ,") for line in out.splitlines() if "'next'" in line]
    assert nexts == ["('__start__',)", "('classify',)", "('reply',)", "()"]
    assert "'reply': 'Sorry about that.'" in out


def test_the_same_thread_carries_the_history_and_a_new_thread_starts_empty(capsys):
    llm = FakeModel()
    second = two_threads(make_chat(llm))
    out = capsys.readouterr().out.splitlines()
    assert second["messages"][-1].text == "I was sent 3 messages"
    assert out == ["I was sent 3 messages", "4 2"]
    assert [len(history) for history in llm.sent] == [1, 3, 1]
