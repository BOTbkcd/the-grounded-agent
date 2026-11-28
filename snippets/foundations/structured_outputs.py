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

from grounded.display import print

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
    print(ticket)
    # endregion late_order
    return email, ticket


# region check_ticket
orders = {
    "4471": {"customer": "dana", "refunded": False},
}

def check_ticket(ticket, customer):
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
    ticket_4471 = Ticket(order_id="4471", issue="late", refund_requested=True)
    ticket_48213 = Ticket(order_id="48213", issue="late", refund_requested=True)

    print(check_ticket(ticket_4471, "dana"))
    print(check_ticket(ticket_4471, "sam"))
    print(check_ticket(ticket_48213, "dana"))
    # endregion check_some_tickets
    return [
        check_ticket(ticket_4471, "dana"),
        check_ticket(ticket_4471, "sam"),
        check_ticket(ticket_48213, "dana"),
    ]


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
    messages = [{"role": "user", "content": "Hi, order 4471 arrived two weeks late. Where is it now?"}]
    reply = client.responses.create(
        model="gpt-6-luna",
        input=messages,
        tools=tools,
        store=False,
    )
    call = next(item for item in reply.output if item.type == "function_call")
    print(call.name)
    print(call.arguments)
    # endregion tool_call
    return messages, reply, call


def tool_result(client, messages, reply, call):
    # region tool_result
    import json

    def get_order(order_id):
        return {"order_id": order_id, "status": "in transit", "expected_delivery": "Friday"}

    result = get_order(**json.loads(call.arguments))
    final = client.responses.create(
        model="gpt-6-luna",
        input=messages
        + reply.output
        + [{"type": "function_call_output", "call_id": call.call_id, "output": json.dumps(result)}],
        tools=tools,
        store=False,
    )
    print(final.output_text)
    # endregion tool_result
    return final


def main():
    # region client
    client = OpenAI()
    # endregion client
    late_order(client)
    check_some_tickets(Ticket)
    messages, reply, call = tool_call(client)
    tool_result(client, messages, reply, call)


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
