"""Structured outputs and tool calls: the model writes a message, your code decides what it means.

Run: uv run python -m snippets.foundations.structured_outputs

Each region below is shown on a page, so it must read on its own: only the standard
library, the OpenAI client, pydantic and names defined inside the region or shown before it.
Environment setup stays outside the regions, at the bottom.
"""

# region imports
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel
# endregion imports

# region import_field
from pydantic import Field
# endregion import_field

# region import_failed
from dataclasses import dataclass

from pydantic import ValidationError
# endregion import_failed

from grounded.config import load_env


# region ticket
class Ticket(BaseModel):
    order_id: str
    issue: Literal["late", "damaged", "wrong_item", "other"]
    refund_requested: bool
# endregion ticket


# region read_ticket
def read_ticket(client, email, schema):
    reply = client.responses.parse(
        model="gpt-6-luna",
        input=[
            {"role": "system", "content": "Extract the support ticket from the customer's email."},
            {"role": "user", "content": email},
        ],
        text_format=schema,
        store=False,
    )
    return reply.output_parsed
# endregion read_ticket


def late_order(client):
    # region late_order
    email = "Hi, order 4471 arrived two weeks late. Can I get my money back?"
    ticket = read_ticket(client, email, Ticket)
    print(ticket.model_dump_json(indent=2))
    # endregion late_order
    return email, ticket


def no_order_number(client):
    # region no_order_number
    email = "My parcel never showed up and I want a refund. Please sort this out."
    ticket = read_ticket(client, email, Ticket)
    print(ticket.model_dump_json(indent=2))
    # endregion no_order_number
    return email, ticket


def nullable_ticket():
    # region nullable_ticket
    class Ticket(BaseModel):
        order_id: str | None = Field(description="Order number, or null if the email has none.")
        issue: Literal["late", "damaged", "wrong_item", "other"]
        refund_requested: bool
    # endregion nullable_ticket
    return Ticket


def no_order_number_again(client, email, Ticket):
    # region no_order_number_again
    ticket = read_ticket(client, email, Ticket)
    print(ticket.model_dump_json(indent=2))
    # endregion no_order_number_again
    return ticket


# region check_ticket
orders = {"4471": {"customer": "dana", "refunded": False}}


def check_ticket(ticket, customer):
    if not ticket.order_id:
        return "Ask the customer for their order number."
    order = orders.get(ticket.order_id)
    if order is None:
        return f"There is no order {ticket.order_id}."
    if order["customer"] != customer:
        return "That order belongs to someone else."
    if ticket.refund_requested and order["refunded"]:
        return "That order was already refunded."
    return None
# endregion check_ticket


def check_some_tickets(Ticket):
    # region check_some_tickets
    mine = Ticket(order_id="4471", issue="late", refund_requested=True)
    invented = Ticket(order_id="48213", issue="late", refund_requested=True)
    print(check_ticket(mine, "dana"))
    print(check_ticket(mine, "sam"))
    print(check_ticket(invented, "dana"))
    # endregion check_some_tickets
    return [check_ticket(mine, "dana"), check_ticket(mine, "sam"), check_ticket(invented, "dana")]


# region read_ticket_safely
@dataclass
class Failed:
    reason: str
    detail: str = ""


def read_ticket_safely(client, email, **limits):
    try:
        reply = client.responses.parse(
            model="gpt-6-luna",
            input=[
                {"role": "system", "content": "Extract the support ticket from the customer's email."},
                {"role": "user", "content": email},
            ],
            text_format=Ticket,
            store=False,
            **limits,
        )
    except ValidationError:
        return Failed("cut off", "the JSON stopped mid-way")
    for item in reply.output:
        if item.type == "message":
            for part in item.content:
                if part.type == "refusal":
                    return Failed("refused", part.refusal)
    if reply.status == "incomplete":
        return Failed("cut off", reply.incomplete_details.reason)
    return reply.output_parsed
# endregion read_ticket_safely


def capped_calls(client, email):
    # region capped_calls
    thinking_ate_it = read_ticket_safely(client, email, max_output_tokens=16)
    cut_mid_json = read_ticket_safely(
        client, email, max_output_tokens=16, reasoning={"effort": "none"}
    )
    print(thinking_ate_it)
    print(cut_mid_json)
    # endregion capped_calls
    return thinking_ate_it, cut_mid_json


# region tool_definition
tools = [
    {
        "type": "function",
        "name": "get_order",
        "description": "Look up one order by its number.",
        "parameters": {
            "type": "object",
            "properties": {"order_id": {"type": "string"}},
            "required": ["order_id"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]
# endregion tool_definition


def tool_call(client):
    # region tool_call
    reply = client.responses.create(
        model="gpt-6-luna",
        input=[{"role": "user", "content": "Hi, order 4471 arrived two weeks late. Where is it now?"}],
        tools=tools,
        store=False,
    )
    call = next(item for item in reply.output if item.type == "function_call")
    print(call.name)
    print(call.arguments)
    # endregion tool_call
    return call


def main():
    # region client
    client = OpenAI()
    # endregion client
    late_order(client)
    email, _ = no_order_number(client)
    nullable = nullable_ticket()
    no_order_number_again(client, email, nullable)
    check_some_tickets(Ticket)
    capped_calls(client, email)
    tool_call(client)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
