from types import SimpleNamespace

import openai
import pytest
from pydantic import BaseModel, ValidationError

from snippets.foundations.structured_outputs import (
    Failed,
    Ticket,
    check_ticket,
    late_order,
    nullable_ticket,
    orders,
    read_ticket,
    read_ticket_safely,
    tool_call,
    tools,
)

EMAIL = "Hi, order 4471 arrived two weeks late. Can I get my money back?"
GOOD = Ticket(order_id="4471", issue="late", refund_requested=True)


def message(*parts):
    return SimpleNamespace(type="message", content=list(parts))


def text_part():
    return SimpleNamespace(type="output_text")


def refusal_part(text="I can't help with that."):
    return SimpleNamespace(type="refusal", refusal=text)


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


def test_the_nullable_ticket_still_lists_every_field_as_required():
    strict = openai.pydantic_function_tool(nullable_ticket(), name="t")["function"]["parameters"]
    assert set(strict["required"]) == {"order_id", "issue", "refund_requested"}
    kinds = {option["type"] for option in strict["properties"]["order_id"]["anyOf"]}
    assert kinds == {"string", "null"}


def test_the_plain_ticket_cannot_say_there_is_no_order_number():
    strict = openai.pydantic_function_tool(Ticket, name="t")["function"]["parameters"]
    assert strict["properties"]["order_id"]["type"] == "string"


def test_the_checks_catch_what_the_schema_cannot():
    assert check_ticket(GOOD, "dana") is None
    assert check_ticket(GOOD, "sam") == "That order belongs to someone else."
    assert check_ticket(Ticket(order_id="48213", issue="late", refund_requested=True), "dana") == (
        "There is no order 48213."
    )
    assert check_ticket(Ticket(order_id="", issue="late", refund_requested=True), "dana") == (
        "Ask the customer for their order number."
    )
    assert check_ticket(nullable_ticket()(order_id=None, issue="other", refund_requested=False), "dana") == (
        "Ask the customer for their order number."
    )


def test_a_refunded_order_cannot_be_refunded_again(monkeypatch):
    monkeypatch.setitem(orders, "9001", {"customer": "dana", "refunded": True})
    refund = Ticket(order_id="9001", issue="damaged", refund_requested=True)
    question = Ticket(order_id="9001", issue="damaged", refund_requested=False)
    assert check_ticket(refund, "dana") == "That order was already refunded."
    assert check_ticket(question, "dana") is None


def test_the_safe_reader_returns_the_ticket_when_all_is_well():
    client = FakeClient(parsed([message(text_part())], GOOD))
    assert read_ticket_safely(client, EMAIL) is GOOD


def test_the_safe_reader_turns_a_refusal_into_a_failure():
    client = FakeClient(parsed([message(refusal_part("No."))]))
    assert read_ticket_safely(client, EMAIL) == Failed("refused", "No.")


def test_the_safe_reader_turns_an_empty_incomplete_reply_into_a_failure():
    client = FakeClient(parsed([], status="incomplete", reason="max_output_tokens"))
    assert read_ticket_safely(client, EMAIL) == Failed("cut off", "max_output_tokens")


def test_the_safe_reader_catches_json_cut_off_mid_way():
    with pytest.raises(ValidationError) as cut:
        Ticket.model_validate_json('{"order_id":"4471","issue":"late')
    client = FakeClient(error=cut.value)
    assert read_ticket_safely(client, EMAIL).reason == "cut off"


def test_the_safe_reader_passes_its_limits_to_the_request():
    client = FakeClient(parsed([message(text_part())], GOOD))
    read_ticket_safely(client, EMAIL, max_output_tokens=16, reasoning={"effort": "none"})
    (body,) = client.bodies
    assert body["max_output_tokens"] == 16
    assert body["reasoning"] == {"effort": "none"}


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
    assert tool_call(client) is call
    (body,) = client.bodies
    assert body["tools"] is tools
