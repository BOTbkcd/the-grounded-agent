import json
from types import SimpleNamespace

import pytest
from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from grounded.request_recorder import requests_sent
from grounded.trace_outline import format_outline, input_shape
from snippets.foundations.graph_state import make_chat, make_model
from snippets.foundations.tracing import failed_call, traced_turns


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("CHAT_MODEL", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")  # building a client needs one


EXPORTER = InMemorySpanExporter()
Langfuse(
    public_key="pk-test",
    secret_key="sk-test",
    base_url="http://127.0.0.1:9",
    span_exporter=EXPORTER,
)


@pytest.fixture
def spans(monkeypatch):
    """Spans the Langfuse client made, kept in memory instead of sent."""
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-test")
    EXPORTER.clear()
    yield EXPORTER


def finished(spans):
    get_client().flush()
    return spans.get_finished_spans()


def test_two_turns_make_two_traces_in_one_session(spans):
    requests_sent(lambda: traced_turns(make_chat(make_model())))
    roots = [s for s in finished(spans) if s.parent is None]
    assert len(roots) == 2
    assert {r.attributes["session.id"] for r in roots} == {"dana"}
    assert {r.attributes["langfuse.trace.name"] for r in roots} == {"support-chat"}


def test_the_graph_the_node_and_the_model_call_each_get_a_row(spans):
    requests_sent(lambda: traced_turns(make_chat(make_model())))
    rows = {(s.name, s.attributes["langfuse.observation.type"]) for s in finished(spans)}
    assert rows == {("LangGraph", "chain"), ("assistant", "chain"), ("ChatOpenAI", "generation")}


def test_a_model_call_outside_a_graph_is_traced_with_the_handler_it_is_given(spans):
    handler = CallbackHandler(public_key="pk-test")
    requests_sent(lambda: failed_call(handler))
    (generation,) = finished(spans)
    assert generation.attributes["langfuse.observation.model.name"] == "gpt-6-lunna"


def obs(name, type, start, parent=None, **kw):
    base = {
        "id": name, "name": name, "type": type, "start_time": start,
        "parent_observation_id": parent, "latency": 1.0, "usage_details": None,
        "model": None, "total_cost": None, "level": "DEFAULT", "status_message": "",
    }
    return SimpleNamespace(**{**base, **kw})


def test_outline_indents_children_and_shows_usage_on_generations():
    rows = format_outline(
        [
            obs("assistant", "CHAIN", 2, parent="graph"),
            obs("graph", "CHAIN", 1),
            obs(
                "model", "GENERATION", 3, parent="assistant", model="m",
                usage_details={"input": 16, "output": 38}, total_cost=0.00005,
            ),
        ]
    ).splitlines()
    assert rows[0].startswith("graph (chain)")
    assert rows[1].startswith("  assistant (chain)")
    assert rows[2].startswith("    model (generation)")
    assert "16 in, 38 out" in rows[2] and "$0.0000500" in rows[2]


def test_outline_marks_errors():
    (row,) = format_outline(
        [obs("model", "GENERATION", 1, level="ERROR", status_message="no such model")]
    ).splitlines()
    assert row.endswith("ERROR: no such model")


def test_input_shape_lists_the_type_of_each_content_item():
    sent = [
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": [{"type": "reasoning"}, {"type": "text", "text": "Hello"}]},
    ]
    generation = SimpleNamespace(input=json.dumps(sent))
    assert input_shape(generation) == "user: text\nassistant: reasoning, text"
