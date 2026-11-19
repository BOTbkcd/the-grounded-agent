import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from grounded.models import model
from snippets.foundations.langchain_core import (
    Ticket,
    capture,
    get_order,
    make_model,
    show_default_request,
    show_explicit_request,
    show_schema_request,
    show_tool_definitions,
    turn,
)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("CHAT_MODEL", raising=False)  # compare against .env.example
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")  # building a client needs one


class FakeModel:
    """Replies with an AIMessage and keeps a copy of every history it was sent."""

    def __init__(self):
        self.sent = []

    def invoke(self, history):
        self.sent.append(list(history))
        return AIMessage(f"reply {len(self.sent)}")


def test_snippets_write_the_books_model_id_literally():
    default = capture(lambda llm: llm.invoke("hi"))
    assert default["body"]["model"] == model("chat").id


def test_the_default_chat_model_talks_to_the_older_api():
    default = show_default_request()
    assert default["url"].endswith("/v1/chat/completions")
    assert "messages" in default["body"] and "input" not in default["body"]


def test_asking_for_the_responses_api_sends_the_request_the_first_topic_built():
    explicit = show_explicit_request()
    assert explicit["url"].endswith("/v1/responses")
    assert explicit["body"]["store"] is False
    (item,) = explicit["body"]["input"]
    assert item["role"] == "user" and item["content"] == "Hi, my order number is 4471."


def test_the_book_model_is_built_for_the_responses_api_without_stored_state():
    llm = make_model()
    assert llm.model_name == model("chat").id
    assert llm.use_responses_api is True and llm.store is False


def test_message_classes_become_the_roles_of_the_first_topic():
    sent = capture(
        lambda llm: llm.invoke([SystemMessage("rules"), HumanMessage("hi")]),
        use_responses_api=True,
    )
    assert [(m["role"], m["content"]) for m in sent["body"]["input"]] == [
        ("system", "rules"),
        ("user", "hi"),
    ]


def test_a_turn_keeps_the_reply_object_and_resends_everything():
    llm, history = FakeModel(), [SystemMessage("rules")]
    turn(llm, history, "my order is 4471")
    turn(llm, history, "what is my order?")

    assert [type(m).__name__ for m in llm.sent[1]] == [
        "SystemMessage",
        "HumanMessage",
        "AIMessage",
        "HumanMessage",
    ]
    assert isinstance(history[-1], AIMessage) and history[-1].text == "reply 2"


def test_a_new_history_carries_nothing_over():
    llm = FakeModel()
    turn(llm, [SystemMessage("rules")], "my order is 4471")
    turn(llm, [SystemMessage("rules")], "what is my order?")
    assert [type(m).__name__ for m in llm.sent[1]] == ["SystemMessage", "HumanMessage"]


def test_tools_are_sent_without_strict_unless_asked():
    plain, strict = show_tool_definitions()
    (plain_tool,) = plain
    (strict_tool,) = strict
    assert "strict" not in plain_tool
    assert strict_tool["strict"] is True
    assert strict_tool["parameters"]["additionalProperties"] is False
    assert plain_tool["name"] == "get_order"
    assert plain_tool["description"] == "Look up one order by its number."


def test_a_tool_call_runs_into_a_tool_message_tied_to_the_call_id():
    call = {"name": "get_order", "args": {"order_id": "4471"}, "id": "call_1", "type": "tool_call"}
    result = get_order.invoke(call)
    assert isinstance(result, ToolMessage)
    assert result.tool_call_id == "call_1"
    assert "4471" in result.content


def test_the_tool_round_trip_sends_call_and_result_back_under_one_id():
    call = {"name": "get_order", "args": {"order_id": "4471"}, "id": "call_1", "type": "tool_call"}
    history = [
        HumanMessage("Where is order 4471?"),
        AIMessage("", tool_calls=[call]),
        get_order.invoke(call),
    ]
    sent = capture(
        lambda llm: llm.bind_tools([get_order], strict=True).invoke(history),
        use_responses_api=True,
        store=False,
    )
    items = sent["body"]["input"]
    assert [i["type"] for i in items] == ["message", "function_call", "function_call_output"]
    assert items[1]["call_id"] == items[2]["call_id"] == "call_1"


def test_structured_output_sends_the_ticket_schema_in_strict_mode():
    text = show_schema_request()
    assert text["format"]["type"] == "json_schema"
    assert text["format"]["strict"] is True
    assert text["format"]["name"] == "Ticket"
    assert set(text["format"]["schema"]["properties"]) == set(Ticket.model_fields)


def test_a_reply_goes_back_whole_with_its_reasoning_block():
    reply = AIMessage(
        content=[
            {"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "abc"},
            {"type": "text", "text": "Hi!", "id": "msg_1"},
        ]
    )
    sent = capture(
        lambda llm: llm.invoke([HumanMessage("hi"), reply, HumanMessage("again")]),
        use_responses_api=True,
        store=False,
    )
    assert [item["type"] for item in sent["body"]["input"]] == [
        "message",
        "reasoning",
        "message",
        "message",
    ]


def test_max_tokens_is_the_max_output_tokens_cap_of_the_earlier_topics():
    sent = capture(lambda llm: llm.invoke("hi"), use_responses_api=True, max_tokens=16)
    assert sent["body"]["max_output_tokens"] == 16


def test_reasoning_effort_given_to_the_constructor_reaches_the_request():
    sent = capture(
        lambda llm: llm.invoke("hi"), use_responses_api=True, reasoning={"effort": "low"}
    )
    assert sent["body"]["reasoning"] == {"effort": "low"}


def test_the_structured_output_request_requires_every_field():
    text = show_schema_request()
    assert text["format"]["schema"]["required"] == ["order_id", "issue", "refund_requested"]
