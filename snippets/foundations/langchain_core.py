"""langchain-core: messages and chat models, the way the rest of the book calls a model.

Run: uv run python -m snippets.foundations.langchain_core

Each region below is shown on a page, so it must read on its own: only the standard
library, langchain-core, langchain-openai, pydantic and names defined inside the region
or shown before it. Environment setup stays outside the regions, at the bottom.
"""

# region imports
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
# endregion imports

# region capture_imports
import json
from contextlib import suppress

import httpx
# endregion capture_imports

# region tool_imports
from langchain_core.tools import tool
# endregion tool_imports

# region schema_imports
from typing import Literal

from pydantic import BaseModel
# endregion schema_imports

from grounded.config import load_env


# region capture
def capture(call, **options):
    sent = []

    def stand_in(request):
        sent.append({"url": str(request.url), "body": json.loads(request.content)})
        return httpx.Response(500)

    llm = ChatOpenAI(
        model="gpt-6-luna",
        api_key="not-a-real-key",
        http_client=httpx.Client(transport=httpx.MockTransport(stand_in)),
        max_retries=0,
        **options,
    )
    with suppress(Exception):
        call(llm)
    return sent[0]
# endregion capture


def show_default_request():
    # region default_request
    default = capture(lambda llm: llm.invoke("Hi, my order number is 4471."))
    print(json.dumps(default, indent=2))
    # endregion default_request
    return default


def show_explicit_request():
    # region explicit_request
    explicit = capture(
        lambda llm: llm.invoke("Hi, my order number is 4471."),
        # highlight-start
        use_responses_api=True,
        store=False,
        # highlight-end
    )
    print(json.dumps(explicit, indent=2))
    # endregion explicit_request
    return explicit


def make_model():
    # region model
    llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, store=False)
    # endregion model
    return llm


def first_call(llm):
    # region first_call
    history = [
        SystemMessage("You help shop customers. Be brief."),
        HumanMessage("Hi, my order number is 4471."),
    ]
    first = llm.invoke(history)
    # endregion first_call
    return history, first


def reply_shape(first):
    # region reply_shape
    print(type(first).__name__)
    print([block["type"] for block in first.content])
    print(first.text)
    print(first.usage_metadata)
    # endregion reply_shape


# region turn
def turn(llm, history, text):
    history.append(HumanMessage(text))
    reply = llm.invoke(history)
    history.append(reply)
    return reply
# endregion turn


def conversation(llm):
    # region conversation
    history = [SystemMessage("You help shop customers. Be brief.")]
    turn(llm, history, "Hi, my order number is 4471.")
    second = turn(llm, history, "What is my order number?")
    print(second.text)
    # endregion conversation
    return history, second


def replayed_history(history):
    # region replayed_history
    sent = capture(lambda llm: llm.invoke(history), use_responses_api=True, store=False)
    print([item["type"] for item in sent["body"]["input"]])
    # endregion replayed_history
    return sent


# region get_order
@tool
def get_order(order_id: str) -> dict:
    """Look up one order by its number."""
    return {"order_id": order_id, "status": "in transit", "expected_delivery": "Friday"}
# endregion get_order


def show_tool_definitions():
    # region tool_definitions
    def tools_sent(**tool_options):
        def call(llm):
            return llm.bind_tools([get_order], **tool_options).invoke("Where is order 4471?")

        return capture(call, use_responses_api=True)["body"]["tools"]

    print(json.dumps(tools_sent(), indent=2))
    strict = tools_sent(strict=True)[0]
    print("strict:", strict["strict"])
    print("additionalProperties:", strict["parameters"]["additionalProperties"])
    # endregion tool_definitions
    return tools_sent(), tools_sent(strict=True)


def tool_request(llm):
    # region tool_request
    with_tools = llm.bind_tools([get_order], strict=True)
    messages = [HumanMessage("Hi, order 4471 arrived two weeks late. Where is it now?")]
    wants_tool = with_tools.invoke(messages)
    print(wants_tool.tool_calls)
    # endregion tool_request
    return with_tools, messages, wants_tool


def tool_result(with_tools, messages, wants_tool):
    # region tool_result
    messages.append(wants_tool)
    for call in wants_tool.tool_calls:
        messages.append(get_order.invoke(call))
    print(messages[-1])
    final = with_tools.invoke(messages)
    print(final.text)
    # endregion tool_result
    return final


# region ticket
class Ticket(BaseModel):
    order_id: str
    issue: Literal["late", "damaged", "wrong_item", "other"]
    refund_requested: bool
# endregion ticket


def read_ticket(llm):
    # region read_ticket
    reader = llm.with_structured_output(Ticket)
    email = "Hi, order 4471 arrived two weeks late. Can I get my money back?"
    ticket = reader.invoke(email)
    print(ticket)
    # endregion read_ticket
    return ticket


def show_schema_request():
    # region schema_request
    sent = capture(
        lambda llm: llm.with_structured_output(Ticket).invoke("Order 4471 was late."),
        use_responses_api=True,
    )
    schema = sent["body"]["text"]["format"]
    print(schema["type"], schema["strict"], schema["schema"]["required"])
    # endregion schema_request
    return sent["body"]["text"]


def cut_off():
    email = "Hi, order 4471 arrived two weeks late. Can I get my money back?"
    # region cut_off
    short = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, store=False, max_tokens=16)

    try:
        short.with_structured_output(Ticket).invoke(email)
    except ValueError as error:
        print(str(error).splitlines()[0])

    result = short.with_structured_output(Ticket, include_raw=True).invoke(email)
    print(result["parsed"], result["raw"].response_metadata["status"])
    # endregion cut_off
    return result


def main():
    llm = make_model()
    show_default_request()
    show_explicit_request()
    _, first = first_call(llm)
    reply_shape(first)
    history, _ = conversation(llm)
    replayed_history(history)
    show_tool_definitions()
    with_tools, messages, wants_tool = tool_request(llm)
    tool_result(with_tools, messages, wants_tool)
    read_ticket(llm)
    show_schema_request()
    cut_off()


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
