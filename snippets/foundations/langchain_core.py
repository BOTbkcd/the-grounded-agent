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

# region tool_imports
from langchain_core.tools import tool
# endregion tool_imports

# region schema_imports
from typing import Literal

from pydantic import BaseModel
# endregion schema_imports

from grounded.config import load_env


def default_request(history):
    # region default_request
    default_llm = ChatOpenAI(model="gpt-6-luna")
    default_llm.invoke(history)
    # endregion default_request


def explicit_request(llm, history):
    # region explicit_request
    llm.invoke(history)
    # endregion explicit_request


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


def replayed_history(llm, history):
    # region replayed_history
    llm.invoke(history)
    # endregion replayed_history


# region get_order
@tool
def get_order(order_id: str) -> dict:
    """Look up one order by its number."""
    return {"order_id": order_id, "status": "in transit", "expected_delivery": "Friday"}
# endregion get_order


def tool_definitions(llm):
    # region tool_definitions
    llm.bind_tools([get_order]).invoke("Where is order 4471?")
    llm.bind_tools([get_order], strict=True).invoke("Where is order 4471?")
    # endregion tool_definitions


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


def schema_request(llm):
    # region schema_request
    llm.with_structured_output(Ticket).invoke("Order 4471 was late.")
    # endregion schema_request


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
    _, first = first_call(llm)
    reply_shape(first)
    conversation(llm)
    with_tools, messages, wants_tool = tool_request(llm)
    tool_result(with_tools, messages, wants_tool)
    read_ticket(llm)
    cut_off()


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
