"""Under the hood of a LangGraph graph: reducers, checkpoints and threads.

Run: uv run python -m snippets.foundations.graph_state

Each region below is shown on a page, so it must read on its own: only the standard
library, langgraph, langchain-core, langchain-openai and names defined inside the region
or shown before it. Environment setup stays outside the regions, at the bottom.
"""

# region imports_graph
from langgraph.graph import END, START, StateGraph
# endregion imports_graph

# region imports_conflict
from typing import TypedDict

from langgraph.errors import InvalidUpdateError
# endregion imports_conflict

# region imports_joined
from operator import add
from typing import Annotated
# endregion imports_joined

# region message_imports
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph.message import add_messages
# endregion message_imports

# region checkpoint_imports
from langgraph.checkpoint.memory import InMemorySaver
# endregion checkpoint_imports

# region chat_imports
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState
# endregion chat_imports

from rich import print

from grounded.config import load_env


# region checks
def check_order_number(state):
    return {"notes": ["mentions an order number"]}

def check_tone(state):
    return {"notes": ["customer is upset"]}
# endregion checks


# region fan_out
def build_notes_graph(state_class):
    builder = StateGraph(state_class)
    builder.add_node("check_order_number", check_order_number)
    builder.add_node("check_tone", check_tone)
    builder.add_edge(START, "check_order_number")
    builder.add_edge(START, "check_tone")
    builder.add_edge("check_order_number", END)
    builder.add_edge("check_tone", END)
    return builder.compile()
# endregion fan_out


def notes_conflict():
    # region conflict
    class Notes(TypedDict):
        email: str
        notes: list[str]

    graph = build_notes_graph(Notes)
    try:
        graph.invoke({"email": "Order 4471 never arrived!!"})
    except InvalidUpdateError as error:
        print(error)
    # endregion conflict


def notes_joined():
    # region joined
    class Notes(TypedDict):
        email: str
        # highlight-next-line
        notes: Annotated[list[str], add]

    graph = build_notes_graph(Notes)
    result = graph.invoke({"email": "Order 4471 never arrived!!"})
    print(result["notes"])
    # endregion joined
    return result


def messages_alone():
    # region messages_alone
    history = [HumanMessage("Hi, I'm Dana.", id="1")]
    history = add_messages(history, [AIMessage("Hello!", id="2")])
    print(len(history), history[-1].content)
    history = add_messages(history, [AIMessage("Hello again!", id="2")])
    print(len(history), history[-1].content)
    # endregion messages_alone
    return history


# region intake_state
class State(TypedDict):
    email: str
    kind: str
    reply: str
# endregion intake_state


# region intake_nodes
def classify(state: State):
    return {"kind": "refund" if "refund" in state["email"].lower() else "other"}


def reply(state: State):
    return {"reply": "Sorry about that." if state["kind"] == "refund" else "Thanks for writing."}
# endregion intake_nodes


def make_intake_graph():
    # region intake_graph
    builder = StateGraph(State)
    builder.add_node("classify", classify)
    builder.add_node("reply", reply)
    builder.add_edge(START, "classify")
    builder.add_edge("classify", "reply")
    builder.add_edge("reply", END)
    # highlight-next-line
    graph = builder.compile(checkpointer=InMemorySaver())
    # endregion intake_graph
    return graph


def show_history(graph):
    # region history
    config = {"configurable": {"thread_id": "intake-1"}}
    graph.invoke({"email": "I want a refund."}, config)
    
    for snapshot in reversed(list(graph.get_state_history(config))):
        print({
            "step": snapshot.metadata["step"],
            "next": snapshot.next,
            "values": snapshot.values,
        })
    # endregion history
    return config


def make_model():
    # region model
    llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, store=False)
    # endregion model
    return llm


def make_chat(llm):
    # region chat
    def assistant(state):
        return {"messages": [llm.invoke(state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("assistant", assistant)
    builder.add_edge(START, "assistant")
    builder.add_edge("assistant", END)
    # highlight-next-line
    chat = builder.compile(checkpointer=InMemorySaver())
    # endregion chat
    return chat


def two_threads(chat):
    # region two_threads
    dana = {"configurable": {"thread_id": "dana"}}
    chat.invoke({"messages": [HumanMessage("Hi, my order number is 4471.")]}, dana)
    second = chat.invoke({"messages": [HumanMessage("What is my order number?")]}, dana)
    print(second["messages"][-1].text)

    sam = {"configurable": {"thread_id": "sam"}}
    chat.invoke({"messages": [HumanMessage("Hi, I need help.")]}, sam)
    print(len(chat.get_state(dana).values["messages"]), len(chat.get_state(sam).values["messages"]))
    # endregion two_threads
    return second


def main():
    llm = make_model()
    notes_conflict()
    notes_joined()
    messages_alone()
    show_history(make_intake_graph())
    two_threads(make_chat(llm))


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
