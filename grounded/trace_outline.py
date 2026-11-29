"""Print a Langfuse trace as a text outline, one row per observation.

Pages show the outline of a real trace in place of a screenshot, so its numbers come from a
recorded run. This module reads the trace back through Langfuse's API and formats it.
"""

import json
import time
from datetime import datetime

from langfuse import get_client


def format_outline(observations) -> str:
    """One row per observation, indented by depth, in start order."""
    by_id = {o.id: o for o in observations}

    def depth(o) -> int:
        parent = by_id.get(o.parent_observation_id)
        return 0 if parent is None else 1 + depth(parent)

    rows = []
    for o in sorted(observations, key=lambda o: o.start_time):
        label = "  " * depth(o) + f"{o.name} ({o.type.lower()})"
        detail = f"{o.latency:.2f} s" if o.latency is not None else ""
        if o.type == "GENERATION":
            usage = o.usage_details or {}
            detail += f"  {o.model}  {usage.get('input', 0)} in, {usage.get('output', 0)} out"
            if o.total_cost:
                detail += f"  ${o.total_cost:.7f}"
        if o.level == "ERROR":
            detail += f"  ERROR: {o.status_message}"
        rows.append((label, detail))
    width = max(len(label) for label, _ in rows)
    return "\n".join(f"{label.ljust(width)}  {detail}" for label, detail in rows)


def input_shape(generation) -> str:
    """The messages a generation was sent, one line each: the role, then the type of each content item."""
    lines = []
    for message in json.loads(generation.input):
        content = message["content"]
        kinds = "text" if isinstance(content, str) else ", ".join(c["type"] for c in content)
        lines.append(f"{message['role']}: {kinds}")
    return "\n".join(lines)


FIELDS = "core,basic,time,model,usage,metrics,io"


def fetch_observations(since: datetime, session_id: str | None = None, trace_id: str | None = None):
    """Return observations grouped by trace id, oldest trace first. Waits for ingestion."""
    api = get_client().api.observations
    for _ in range(20):
        page = api.get_many(
            session_id=session_id, trace_id=trace_id, from_start_time=since, fields=FIELDS, limit=100
        )
        traces: dict[str, list] = {}
        for o in page.data:
            traces.setdefault(o.trace_id, []).append(o)
        if traces and all(any(o.type == "GENERATION" for o in obs) for obs in traces.values()):
            return dict(sorted(traces.items(), key=lambda t: min(o.start_time for o in t[1])))
        time.sleep(3)
    raise TimeoutError("the trace did not arrive in Langfuse")
