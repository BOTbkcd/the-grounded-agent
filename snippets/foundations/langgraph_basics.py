"""LangGraph in one page: state, nodes and edges.

Run: uv run python -m snippets.foundations.langgraph_basics

Each region below is shown on a page, so it must read on its own: only the standard
library, langgraph, langchain-core, langchain-openai, pydantic and names defined inside
the region or shown before it. Environment setup stays outside the regions, at the bottom.
"""

# region imports
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
# endregion imports

# region model_imports
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel
# endregion model_imports

# region message_imports
from langchain_core.messages import AIMessage
from langgraph.graph import MessagesState
# endregion message_imports

from grounded.config import load_env


# region state
class State(TypedDict):
    email: str
    kind: str
    reply: str
# endregion state


# region nodes
def classify(state: State):
    kind = "refund" if "refund" in state["email"].lower() else "other"
    return {"kind": kind}


def reply_refund(state: State):
    return {"reply": "Sorry about that. We'll start your refund today."}


def reply_other(state: State):
    return {"reply": "Thanks for writing. A person will reply soon."}
# endregion nodes


# region route
def route(state: State) -> Literal["reply_refund", "reply_other"]:
    return "reply_refund" if state["kind"] == "refund" else "reply_other"
# endregion route


# region build
def build_graph(classify_node):
    builder = StateGraph(State)
    builder.add_node("classify", classify_node)
    builder.add_node("reply_refund", reply_refund)
    builder.add_node("reply_other", reply_other)
    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", route)
    builder.add_edge("reply_refund", END)
    builder.add_edge("reply_other", END)
    return builder.compile()


graph = build_graph(classify)
# endregion build


def run_graph(graph):
    # region run
    from pprint import pprint

    refund = graph.invoke({"email": "Hi, my order 4471 arrived two weeks late. I want a refund."})
    pprint(refund, sort_dicts=False)
    other = graph.invoke({"email": "Do you ship to Canada?"})
    pprint(other, sort_dicts=False)
    # endregion run
    return refund, other


def watch_run(graph):
    # region stream
    email = "Hi, my order 4471 arrived two weeks late. I want a refund."
    for update in graph.stream({"email": email}, stream_mode="updates"):
        print(update)
    # endregion stream


def keyword_miss(graph):
    # region keyword_miss
    email = "My parcel never showed up. I want my money back."
    print(graph.invoke({"email": email})["kind"])
    # endregion keyword_miss
    return email


def make_model():
    # region model
    llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, store=False)
    # endregion model
    return llm


# region triage
class Triage(BaseModel):
    kind: Literal["refund", "other"]
# endregion triage


def make_classifier(llm):
    # region classify_with_model
    triage = llm.with_structured_output(Triage)

    def classify_with_model(state: State):
        answer = triage.invoke(
            [
                SystemMessage("Does the customer want a refund? Answer refund or other."),
                HumanMessage(state["email"]),
            ]
        )
        return {"kind": answer.kind}
    # endregion classify_with_model
    return classify_with_model


def swap_classifier(email, classify_with_model):
    # region swap
    graph = build_graph(classify_with_model)
    print(graph.invoke({"email": email})["kind"])
    # endregion swap
    return graph


# region list_state
class ListState(TypedDict):
    messages: list
# endregion list_state


# region greet
def greet(state):
    return {"messages": [AIMessage("Hello! How can I help?")]}
# endregion greet


def overwrite_demo():
    # region overwrite
    builder = StateGraph(ListState)
    builder.add_node("greet", greet)
    builder.add_edge(START, "greet")
    builder.add_edge("greet", END)
    result = builder.compile().invoke({"messages": [HumanMessage("Hi, I'm Dana.")]})
    print([message.type for message in result["messages"]])
    # endregion overwrite
    return result


def messages_state_demo():
    # region messages_state
    builder = StateGraph(MessagesState)
    builder.add_node("greet", greet)
    builder.add_edge(START, "greet")
    builder.add_edge("greet", END)
    result = builder.compile().invoke({"messages": [HumanMessage("Hi, I'm Dana.")]})
    print([message.type for message in result["messages"]])
    # endregion messages_state
    return result


def make_chat(llm):
    # region assistant
    def assistant(state):
        return {"messages": [llm.invoke(state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("assistant", assistant)
    builder.add_edge(START, "assistant")
    builder.add_edge("assistant", END)
    chat = builder.compile()
    # endregion assistant
    return chat


def two_questions(chat):
    # region two_questions
    first = chat.invoke({"messages": [HumanMessage("Hi, my order number is 4471.")]})
    second = chat.invoke({"messages": [HumanMessage("What is my order number?")]})
    print([message.type for message in first["messages"]])
    print([message.type for message in second["messages"]])
    print(second["messages"][-1].text)
    # endregion two_questions
    return first, second


def main():
    llm = make_model()
    run_graph(graph)
    watch_run(graph)
    email = keyword_miss(graph)
    swap_classifier(email, make_classifier(llm))
    overwrite_demo()
    messages_state_demo()
    two_questions(make_chat(llm))


if __name__ == "__main__":
    load_env()  # reads OPENAI_API_KEY from .env
    main()
