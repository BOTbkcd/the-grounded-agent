import json
from types import SimpleNamespace

import openai
from pydantic import BaseModel

from snippets.foundations.structured_outputs import (
    Ticket,
    check_ticket,
    late_order,
    orders,
    read_ticket,
    tool_call,
    tool_result,
    tools,
)

EMAIL = "Hi, order 4471 arrived two weeks late. Can I get my money back?"
GOOD = Ticket(order_id="4471", issue="late", refund_requested=True)


def message(*parts):
    return SimpleNamespace(type="message", content=list(parts))


def text_part():
    return SimpleNamespace(type="output_text")


class FakeClient:
    """Records every request body and replies with a ready-made response."""

    def __init__(self, reply=None, error=None):
        self.reply = reply
        self.error = error
        self.bodies = []
        self.responses = SimpleNamespace(parse=self._call, create=self._call)

    def _call(self, **body):
        self.bodies.append(body)
        if self.error:
            raise self.error
        return self.reply


def parsed(output, parsed_value=None, status="completed", reason=None):
    return SimpleNamespace(
        output=output,
        output_parsed=parsed_value,
        status=status,
        incomplete_details=SimpleNamespace(reason=reason) if reason else None,
    )


def test_the_reader_asks_for_the_ticket_in_the_system_message_and_the_email_in_the_user_one():
    client = FakeClient(parsed([message(text_part())], GOOD))
    assert read_ticket(client, EMAIL, Ticket) is GOOD
    (body,) = client.bodies
    assert body["text_format"] is Ticket
    assert body["store"] is False
    assert [m["role"] for m in body["input"]] == ["system", "user"]
    assert body["input"][1]["content"] == EMAIL


def test_the_page_runs_the_same_reader_on_the_late_order_email():
    client = FakeClient(parsed([message(text_part())], GOOD))
    email, ticket = late_order(client)
    assert email == EMAIL and ticket is GOOD
    assert client.bodies[0]["input"][1]["content"] == EMAIL


def test_the_checks_catch_what_the_schema_cannot():
    assert check_ticket(GOOD, "dana") is None
    assert check_ticket(GOOD, "sam") == "That order belongs to someone else."
    assert check_ticket(Ticket(order_id="48213", issue="late", refund_requested=True), "dana") == (
        "There is no order 48213."
    )


def test_a_refunded_order_cannot_be_refunded_again(monkeypatch):
    monkeypatch.setitem(orders, "9001", {"customer": "dana", "refunded": True})
    refund = Ticket(order_id="9001", issue="damaged", refund_requested=True)
    question = Ticket(order_id="9001", issue="damaged", refund_requested=False)
    assert check_ticket(refund, "dana") == "That order was already refunded."
    assert check_ticket(question, "dana") is None


def test_the_tool_schema_is_the_schema_the_sdk_builds_for_a_model():
    class GetOrder(BaseModel):
        order_id: str

    def without_titles(schema):
        if isinstance(schema, dict):
            return {k: without_titles(v) for k, v in schema.items() if k != "title"}
        return schema

    built = openai.pydantic_function_tool(GetOrder, name="get_order")["function"]["parameters"]
    (tool,) = tools
    assert tool["strict"] is True
    assert tool["parameters"] == without_titles(built)


def test_the_tool_call_demo_picks_the_function_call_out_of_the_output():
    call = SimpleNamespace(type="function_call", name="get_order", arguments='{"order_id":"4471"}')
    client = FakeClient(SimpleNamespace(output=[message(text_part()), call]))
    messages, reply, found = tool_call(client)
    assert found is call
    assert reply.output == [*reply.output[:1], call]
    (body,) = client.bodies
    assert body["tools"] is tools
    assert body["input"] is messages


def test_the_result_goes_back_with_the_call_id_and_the_whole_conversation():
    call = SimpleNamespace(
        type="function_call", name="get_order", arguments='{"order_id":"4471"}', call_id="call_1"
    )
    first = SimpleNamespace(output=[call])
    client = FakeClient(SimpleNamespace(output_text="It is on its way."))
    messages = [{"role": "user", "content": "Where is order 4471?"}]
    final = tool_result(client, messages, first, call)
    assert final.output_text == "It is on its way."
    (body,) = client.bodies
    assert body["input"][:2] == [messages[0], call]
    item = body["input"][2]
    assert item["type"] == "function_call_output" and item["call_id"] == "call_1"
    assert json.loads(item["output"])["order_id"] == "4471"
    assert body["tools"] is tools
