"""Test setup: a small data folder and fake SPiKE servers (MCP and A2A), made before the site's modules are imported
(spike.py and recommender.py read their settings at import). No real SPiKE server and no Claude call is used.

    data      25 comics (c01 … c25, c01 the most reviewed, c03 is "Naruto"; odd ones are #판타지, even ones #로맨스
              #일상), readers r_reason (12 seen: the 'reason' demo reader),
              r_eval (an evaluation reader) and r_new (not in the training data: SPiKE refuses its user_id)
    FAKE      the fake SPiKE: MCP tools recommend / score_items over these comics, A2A SendMessage that completes
              with two comics and their reasons. FAKE.calls records what came in; FAKE.mode "down" makes both 503
"""
import json
import os
import socket
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

ITEMS = [{"id": f"c{n:02d}", "title": "Naruto" if n == 3 else f"Comic {n:02d}",
          "authors": [f"Author {n % 5}"], "n_reviews": 1000 - n * 10, "rating": 3.5 + (n % 10) / 10,
          "tags": ["판타지"] if n % 2 else ["로맨스", "일상"], "kind": "series" if n % 3 else "book",
          "year": 2000 + n, "desc": f"About comic {n}.", "cover": None} for n in range(1, 26)]
IDS = [it["id"] for it in ITEMS]
READERS = {"r_reason": IDS[:12], "r_eval": IDS[:6], "r_new": IDS[:2]}
TRAINED = {"r_reason", "r_eval"}          # the users the fake SPiKE knows
EVAL = {"summary": {"k": 20, "users": 2, "recall": 0.25, "recall_pop": 0.1, "ratio": 2.5},
        "users": {"r_eval": {"hits": 2, "train": IDS[:4], "valid": IDS[4:6], "test": IDS[6:9]}}}
REVIEWS = {"r_eval": {"c01": [5, "Great.", 1700000000]}}


def write_data(folder: str) -> None:
    for name, value in [("items.json", ITEMS), ("readers.json", READERS), ("eval_spike.json", EVAL),
                        ("reviews.json", REVIEWS), ("users.json", {})]:
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            json.dump(value, f, ensure_ascii=False)


class FakeSpike:
    """The fake SPiKE servers' state: what they answer and what they were asked."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.mode = "ok"                  # ok / down (503) / html (200 with a page that is not JSON)
        self.session = "s1"               # the MCP session the server knows (change it = the server restarted)
        self.calls = []                   # (tool or "SendMessage", arguments or message)

    def tool(self, name, args):
        self.calls.append((name, args))
        if args.get("user_id") and args["user_id"] not in TRAINED:
            return {"isError": True, "content": [{"type": "text", "text": f"학습 데이터에 없는 사용자입니다: {args['user_id']}"}]}
        seen = set(READERS.get(args.get("user_id"), [])) | set(args.get("user_items") or [])
        if name == "recommend":
            skip = seen | {args.get("viewing_item")}
            ids = [i for i in reversed(IDS) if i not in skip][:args.get("n", 10)]
            out = {"items": [{"rank": k + 1, "item_id": i, "name": i, "score": 10.0 - k} for k, i in enumerate(ids)]}
        else:                                                     # score_items: c25 best, c01 worst
            out = {"items": [{"item_id": c, "score": float(IDS.index(c)) if c in IDS else None}
                             for c in args["candidates"]]}
        return {"isError": False, "content": [], "structuredContent": out}

    def send(self, message):
        self.calls.append(("SendMessage", message))
        data = next((p["data"] for p in message["parts"] if "data" in p), {})
        n = int(data.get("n", 6))
        items = [{"item_id": i, "reason": f"보신 「{i}」에 가까운 만화예요"} for i in IDS[-n:]]
        return {"task": {"id": "t1", "contextId": message.get("contextId") or "ctx1",
                         "status": {"state": "TASK_STATE_COMPLETED"},
                         "artifacts": [{"parts": [{"text": "골랐어요."},
                                                  {"data": {"kind": "list", "items": items,
                                                            "reason_summary": "보신 만화 중심으로 골랐어요"}}]}]}}


FAKE = FakeSpike()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if FAKE.mode == "down":
            return self.reply(503, b"")
        if FAKE.mode == "html":
            return self.reply(200, b"<html>proxy error</html>")
        if self.path.startswith("/mcp"):
            method = body.get("method")
            if method == "initialize":
                return self.reply(200, {"jsonrpc": "2.0", "id": body["id"], "result": {}},
                                  {"mcp-session-id": FAKE.session})
            if self.headers.get("Mcp-Session-Id") != FAKE.session:
                return self.reply(404, {"error": "Session not found"})
            if method == "notifications/initialized":
                return self.reply(202, b"")
            result = FAKE.tool(body["params"]["name"], body["params"]["arguments"])
            return self.reply(200, {"jsonrpc": "2.0", "id": body["id"], "result": result})
        return self.reply(200, {"jsonrpc": "2.0", "id": body["id"], "result": FAKE.send(body["params"]["message"])})

    def reply(self, status, out, headers=None):
        raw = out if isinstance(out, bytes) else json.dumps(out).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


SERVER = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=SERVER.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{SERVER.server_address[1]}"
CLOSED = f"http://127.0.0.1:{free_port()}"                 # nothing listens here: SPiKE is down

DATA = tempfile.mkdtemp(prefix="comics-test-data-")
write_data(DATA)
os.environ.update(COMICS_DATA_DIR=DATA, SPIKE_KEY="spk_comics_test", SPIKE_MCP_URL=BASE + "/mcp",
                  SPIKE_AGENT_URL=BASE + "/")
for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_WORKSPACE_ID"):
    os.environ.pop(name, None)            # the site's Claude is never called: the chatbot says it is off

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def fake():
    """The fake SPiKE, back to normal for every test."""
    FAKE.reset()
    yield FAKE
    FAKE.reset()
