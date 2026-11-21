"""Record the HTTP requests a chat model sends, without calling OpenAI.

Pages show a call and the request it sent. To get that request, this module starts a
small stand-in server on this machine and points the OpenAI settings at it through
environment variables, so the code a page shows runs unchanged. The stand-in answers
every request with a valid reply, so the page's code runs to the end.
"""

import json
import os
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer

REPLY_TEXT = json.dumps({"order_id": "4471", "issue": "late", "refund_requested": True})
USAGE = {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}


def _reply_for(path: str) -> dict:
    if path.endswith("/chat/completions"):
        return {
            "id": "chatcmpl-1",
            "object": "chat.completion",
            "created": 0,
            "model": "stand-in",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": REPLY_TEXT},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 0,
        "model": "stand-in",
        "status": "completed",
        "output": [
            {
                "type": "message",
                "id": "msg_1",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": REPLY_TEXT, "annotations": []}],
            }
        ],
        "usage": USAGE,
    }


@contextmanager
def recorded_requests():
    """Yield a list that fills with {"path", "body"} for each request sent while inside."""
    sent: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            sent.append({"path": self.path, "body": body})
            reply = json.dumps(_reply_for(self.path)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    names = ("OPENAI_API_BASE", "OPENAI_API_KEY")
    saved = {name: os.environ.get(name) for name in names}
    os.environ["OPENAI_API_BASE"] = f"http://127.0.0.1:{server.server_port}/v1"
    os.environ["OPENAI_API_KEY"] = "not-a-real-key"
    try:
        yield sent
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        server.shutdown()
        server.server_close()


def requests_sent(run) -> list[dict]:
    """Call run() with the stand-in server active and return the requests it sent."""
    with recorded_requests() as sent:
        run()
    return sent
