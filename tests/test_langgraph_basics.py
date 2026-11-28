import pytest
from langchain_core.messages import AIMessage

from grounded.models import model
from snippets.foundations.langgraph_basics import (
    Triage,
    build_graph,
    classify,
    graph,
    keyword_miss,
    make_chat,
    make_classifier,
    make_model,
    messages_state_demo,
    overwrite_demo,
    route,
    run_graph,
    swap_classifier,
    two_questions,
    watch_run,
)

REFUND_EMAIL = "Hi, my order 4471 arrived two weeks late. I want a refund."


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("CHAT_MODEL", raising=False)  # compare against .env.example
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")  # building a client needs one


class FakeModel:
    """Answers any history with an AIMessage and keeps a copy of what it was sent."""

    def __init__(self, kind="refund"):
        self.sent = []
        self.kind = kind

    def invoke(self, history):
        self.sent.append(list(history))
        return AIMessage(f"reply {len(self.sent)}")

    def with_structured_output(self, schema):
        assert schema is Triage
        parent = self

        class Structured:
            def invoke(self, history):
                parent.sent.append(list(history))
                return Triage(kind=parent.kind)

        return Structured()


def test_the_book_model_is_built_for_the_responses_api_without_stored_state():
    llm = make_model()
    assert llm.model_name == model("chat").id
    assert llm.use_responses_api is True and llm.store is False


def test_a_node_returns_only_the_keys_it_changes():
    assert classify({"email": REFUND_EMAIL}) == {"kind": "refund"}
    assert classify({"email": "Do you ship to Canada?"}) == {"kind": "other"}


def test_the_route_picks_the_next_node_from_the_state():
    assert route({"kind": "refund"}) == "reply_refund"
    assert route({"kind": "other"}) == "reply_other"


def test_the_graph_fills_in_every_key_of_the_state():
    refund, other = run_graph(graph)
    assert refund["kind"] == "refund" and refund["reply"].startswith("Sorry")
    assert other["kind"] == "other" and other["reply"].startswith("Thanks")
    assert refund["email"] == REFUND_EMAIL


def test_streaming_shows_which_node_wrote_what(capsys):
    watch_run(graph)
    lines = capsys.readouterr().out.splitlines()
    assert [line.split("'")[1] for line in lines] == ["classify", "reply_refund"]


def test_the_keyword_rule_misses_a_refund_asked_for_in_other_words(capsys):
    email = keyword_miss(graph)
    assert capsys.readouterr().out.strip() == "other"
    assert "refund" not in email


def test_swapping_the_classifier_changes_the_route_and_nothing_else(capsys):
    llm = FakeModel(kind="refund")
    swapped = swap_classifier("My parcel never showed up. I want my money back.", make_classifier(llm))
    assert capsys.readouterr().out.strip() == "refund"
    assert swapped.invoke({"email": "x"})["reply"].startswith("Sorry")
    # the original graph is untouched
    assert build_graph(classify).invoke({"email": "x"})["kind"] == "other"
    assert [m.type for m in llm.sent[0]] == ["system", "human"]


def test_a_plain_list_in_the_state_is_overwritten_by_the_node(capsys):
    overwrite_demo()
    out = capsys.readouterr().out
    assert "AIMessage" in out and "HumanMessage" not in out


def test_messages_state_keeps_the_input_and_adds_the_reply(capsys):
    messages_state_demo()
    out = capsys.readouterr().out
    assert out.index("HumanMessage") < out.index("AIMessage")


def test_each_invoke_starts_from_its_own_input_alone(capsys):
    llm = FakeModel()
    second = two_questions(make_chat(llm))
    out = capsys.readouterr().out
    assert out.splitlines() == ["2", "reply 2"]
    assert [len(history) for history in llm.sent] == [1, 1]
    assert second["messages"][0].content == "What is my order number?"
