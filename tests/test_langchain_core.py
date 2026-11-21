import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI

from grounded.models import model
from grounded.request_recorder import requests_sent
from snippets.foundations.langchain_core import (
    Ticket,
    default_request,
    explicit_request,
    first_call,
    get_order,
    make_model,
    replayed_history,
    schema_request,
    tool_definitions,
    turn,
)

HISTORY = [
    SystemMessage("You help shop customers. Be brief."),
    HumanMessage("Hi, my order number is 4471."),
]


@pytest.fixture(autouse=True)
def book_model(monkeypatch):
    monkeypatch.delenv("CHAT_MODEL", raising=False)  # compare against .env.example


class FakeModel:
    """Replies with an AIMessage and keeps a copy of every history it was sent."""

    def __init__(self):
        self.sent = []

    def invoke(self, history):
        self.sent.append(list(history))
        return AIMessage(f"reply {len(self.sent)}")


def test_snippets_write_the_books_model_id_literally():
    (sent,) = requests_sent(lambda: default_request(HISTORY))
    assert sent["body"]["model"] == model("chat").id


def test_the_default_chat_model_talks_to_the_older_api():
    (sent,) = requests_sent(lambda: default_request(HISTORY))
    assert sent["path"].endswith("/chat/completions")
    assert "messages" in sent["body"] and "input" not in sent["body"]


def test_asking_for_the_responses_api_sends_the_request_the_first_topic_built():
    (sent,) = requests_sent(lambda: explicit_request(make_model(), HISTORY))
    assert sent["path"].endswith("/responses")
    assert sent["body"]["store"] is False
    items = sent["body"]["input"]
    assert [(i["role"], i["content"]) for i in items] == [
        ("system", "You help shop customers. Be brief."),
        ("user", "Hi, my order number is 4471."),
    ]


def test_the_book_model_is_built_for_the_responses_api_without_stored_state():
    llm = make_model()
    assert llm.model_name == model("chat").id
    assert llm.use_responses_api is True and llm.store is False


def test_the_first_call_sends_the_history_it_builds():
    (sent,) = requests_sent(lambda: first_call(make_model()))
    assert len(sent["body"]["input"]) == 2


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


def test_a_reply_goes_back_whole_with_its_reasoning_block():
    reply = AIMessage(
        content=[
            {"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "abc"},
            {"type": "text", "text": "Hi!", "id": "msg_1"},
        ]
    )
    history = [HumanMessage("hi"), reply, HumanMessage("again")]
    (sent,) = requests_sent(lambda: replayed_history(make_model(), history))
    assert [item["type"] for item in sent["body"]["input"]] == [
        "message",
        "reasoning",
        "message",
        "message",
    ]


def test_tools_are_sent_without_strict_unless_asked():
    plain, strict = requests_sent(lambda: tool_definitions(make_model()))
    (plain_tool,) = plain["body"]["tools"]
    (strict_tool,) = strict["body"]["tools"]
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
    (sent,) = requests_sent(
        lambda: make_model().bind_tools([get_order], strict=True).invoke(history)
    )
    items = sent["body"]["input"]
    assert [i["type"] for i in items] == ["message", "function_call", "function_call_output"]
    assert items[1]["call_id"] == items[2]["call_id"] == "call_1"


def test_structured_output_sends_the_ticket_schema_in_strict_mode():
    (sent,) = requests_sent(lambda: schema_request(make_model()))
    schema = sent["body"]["text"]["format"]
    assert schema["type"] == "json_schema" and schema["strict"] is True
    assert schema["name"] == "Ticket"
    assert set(schema["schema"]["properties"]) == set(Ticket.model_fields)
    assert schema["schema"]["required"] == ["order_id", "issue", "refund_requested"]


def test_max_tokens_is_the_max_output_tokens_cap_of_the_earlier_topics():
    (sent,) = requests_sent(
        lambda: ChatOpenAI(model="gpt-6-luna", use_responses_api=True, max_tokens=16).invoke("hi")
    )
    assert sent["body"]["max_output_tokens"] == 16


def test_reasoning_effort_given_to_the_constructor_reaches_the_request():
    (sent,) = requests_sent(
        lambda: ChatOpenAI(
            model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "low"}
        ).invoke("hi")
    )
    assert sent["body"]["reasoning"] == {"effort": "low"}
