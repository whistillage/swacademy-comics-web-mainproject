"""추천 에이전트 (A2A 서버, 임시 버전)

A2A(Agent2Agent) 표준 형식으로 다른 에이전트의 추천 요청을 받는 서버예요.
- 에이전트 소개 카드: GET  /.well-known/agent-card.json
- 메시지 보내기:      POST /   (JSON-RPC 2.0, method "message/send")

지금은 "함께 본 만화" 임시 추천을 돌려주고,
태현의 SPiKE 추천 에이전트가 생기면 웹사이트는 주소(REC_AGENT_URL)만 바꾸면 돼요.

요청 메시지의 data 부분 예시:
  {"skill": "recommend", "user_id": "...", "seen": ["s_naruto"], "k": 10, "tag": "로맨스"}
  {"skill": "similar", "item_id": "s_naruto", "k": 10}
응답 메시지의 data 부분:
  {"items": [{"id": ..., "score": ...}, ...], "source": "설명"}

따로 실행: python rec_agent.py  (기본 포트 9101)
"""
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from recommender import Recommender

AGENT_CARD = {
    "protocolVersion": "0.3.0",
    "name": "Comics Recommendation Agent (temporary)",
    "description": "만화 추천 에이전트. 사용자가 본 만화나 기준 만화를 받아 추천 목록을 돌려준다. "
                   "지금은 '함께 본 만화' 임시 추천이며 이후 SPiKE 모델로 교체 예정.",
    "url": "",  # 실행할 때 채움
    "version": "0.1.0",
    "preferredTransport": "JSONRPC",
    "capabilities": {"streaming": False, "pushNotifications": False},
    "defaultInputModes": ["application/json", "text/plain"],
    "defaultOutputModes": ["application/json", "text/plain"],
    "skills": [
        {"id": "recommend", "name": "개인 추천",
         "description": "본 만화 목록(seen)이나 데이터 속 독자 ID(user_id)로 아직 안 본 만화를 추천. tag로 장르를 좁힐 수 있음",
         "tags": ["recommendation", "comics"]},
        {"id": "similar", "name": "비슷한 만화",
         "description": "기준 만화(item_id)를 본 독자들이 함께 본 만화",
         "tags": ["similar-items", "comics"]},
    ],
}


def handle_skill(rec, data):
    k = int(data.get("k", 10))
    skill = data.get("skill", "recommend")
    if skill == "similar":
        iid = data.get("item_id")
        sims = dict(rec.neighbors.get(iid, []))
        items = [{"id": i, "score": round(sims.get(i, 0), 4)} for i in rec.similar(iid, k * 3)]
        source = "이 만화를 본 독자들이 함께 본 만화"
    else:
        seen = data.get("seen", [])
        ranked, source = rec.recommend(seen, data.get("user_id"), k=len(rec.items) if data.get("tag") else k * 3)
        items = [{"id": i, "score": None} for i in ranked]
    tag = data.get("tag")
    if tag:
        items = [x for x in items if tag in rec.items.get(x["id"], {}).get("tags", [])]
    exclude = set(data.get("exclude", []))
    items = [x for x in items if x["id"] not in exclude][:k]
    return {"items": items, "source": source}


def make_handler(rec, card):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):   # 콘솔 기록 끄기
            pass

        def _send(self, code, obj):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/.well-known/agent-card.json", "/.well-known/agent.json"):
                self._send(200, card)
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            try:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            except json.JSONDecodeError:
                return self._send(200, {"jsonrpc": "2.0", "id": None,
                                        "error": {"code": -32700, "message": "Parse error"}})
            rid = req.get("id")
            if req.get("method") != "message/send":
                return self._send(200, {"jsonrpc": "2.0", "id": rid,
                                        "error": {"code": -32601, "message": "Method not found"}})
            msg = req.get("params", {}).get("message", {})
            data = {}
            for p in msg.get("parts", []):
                if p.get("kind") == "data":
                    data.update(p.get("data", {}))
            try:
                result = handle_skill(rec, data)
            except Exception as e:  # 잘못된 요청
                return self._send(200, {"jsonrpc": "2.0", "id": rid,
                                        "error": {"code": -32602, "message": f"Invalid params: {e}"}})
            reply = {
                "kind": "message", "role": "agent", "messageId": str(uuid.uuid4()),
                "contextId": msg.get("contextId") or str(uuid.uuid4()),
                "parts": [{"kind": "text", "text": f"{len(result['items'])}개 추천 ({result['source']})"},
                          {"kind": "data", "data": result}],
            }
            self._send(200, {"jsonrpc": "2.0", "id": rid, "result": reply})
    return Handler


def start_server(rec=None, port=9101, background=True):
    """에이전트 서버 시작. 이미 켜져 있으면(포트 사용 중) None"""
    rec = rec or Recommender()
    card = dict(AGENT_CARD, url=f"http://localhost:{port}/")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(rec, card))
    except OSError:
        return None
    if background:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    else:
        print(f"추천 에이전트 실행 중: http://localhost:{port}/.well-known/agent-card.json")
        server.serve_forever()
    return server


if __name__ == "__main__":
    start_server(background=False)
