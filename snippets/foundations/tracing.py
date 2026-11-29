"""Tracing a LangGraph assistant with Langfuse.

Run: uv run python -m snippets.foundations.tracing

Each region below is shown on a page, so it must read on its own: only the standard
library, langgraph, langchain-core, langchain-openai, openai, langfuse and names defined inside
the region or shown before it. `chat` is the checkpointed assistant from the topic on
reducers, checkpoints and threads. Environment setup stays outside the regions.
"""

# region imports
from langchain_core.messages import HumanMessage
from langfuse import get_client, propagate_attributes
from langfuse.langchain import CallbackHandler
# endregion imports

# region failure_imports
from langchain_openai import ChatOpenAI
from openai import NotFoundError
# endregion failure_imports

from grounded.config import load_env
from snippets.foundations.graph_state import make_chat, make_model


def traced_turns(chat):
    # region traced_turns
    with propagate_attributes(session_id="dana", trace_name="support-chat"):
        langfuse_handler = CallbackHandler()
        dana = {
            "configurable": {"thread_id": "dana"},
            "callbacks": [langfuse_handler]
        }
        chat.invoke({"messages": [HumanMessage("Hi, my order number is 4471.")]}, dana)
        second = chat.invoke({"messages": [HumanMessage("What is my order number?")]}, dana)

    print(second["messages"][-1].text)
    
    get_client().flush()
    # endregion traced_turns
    return langfuse_handler


def failed_call(langfuse_handler):
    # region failed_call
    broken = ChatOpenAI(model="gpt-6-lunna", use_responses_api=True, store=False)
    try:
        broken.invoke("Hi", config={"callbacks": [langfuse_handler]})
    except NotFoundError as error:
        print(type(error).__name__)
    get_client().flush()
    # endregion failed_call


def main():
    handler = traced_turns(make_chat(make_model()))
    failed_call(handler)


if __name__ == "__main__":
    load_env()  # reads the OpenAI and Langfuse keys from .env
    main()
