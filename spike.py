"""SPiKE 추천 서버 부르기 (표준 라이브러리만 사용)

추천은 사이트 안에서 계산하지 않고 SPiKE 쪽에 묻는다 (「SPiKE 사이트 호출 안내서」).
  - 페이지 추천 (추천 화면, 비슷한 만화, 추천순 정렬, 추천 검증) → MCP 서버의 도구 recommend, score_items
  - 챗봇의 추천 요청 → A2A 추천 에이전트 (손님의 말 + 참고 데이터)

설정 (환경 변수)
  SPIKE_KEY        사이트 접근 키 (spk_comics_…). git에 올리지 않는다
  SPIKE_MCP_URL    MCP 서버 (기본 http://127.0.0.1:9301/mcp)
  SPIKE_AGENT_URL  추천 에이전트 (기본 http://127.0.0.1:9302/)
"""
import http.client
import json
import os
import socket
import threading
import urllib.error
import urllib.request
import uuid

KEY = os.environ.get("SPIKE_KEY", "").strip()
MCP_URL = os.environ.get("SPIKE_MCP_URL", "http://127.0.0.1:9301/mcp")
AGENT_URL = os.environ.get("SPIKE_AGENT_URL", "http://127.0.0.1:9302/")
DOMAIN = "comics"
PROTOCOL = "2025-11-25"
FAIL_TEXT = "지금은 추천할 수 없어요. 잠시 뒤에 다시 물어봐 주세요."


class SpikeDown(Exception):
    """SPiKE 쪽에 닿지 않음 (꺼짐, 시간 초과, 키 오류): 페이지는 대체 목록, 챗봇은 FAIL_TEXT"""


class SpikeToolError(Exception):
    """도구가 돌려준 오류 (예: 학습 데이터에 없는 독자). 글은 한국어 이유"""


def _json(raw):
    """본문의 JSON. 비었거나 JSON이 아니면 None (부른 쪽이 SpikeDown으로 바꾼다)"""
    try:
        return json.loads(raw) if raw else None
    except ValueError:
        return None


def _post(url, body, headers, timeout):
    """(상태 코드, 머리글, JSON 또는 None). 연결 실패와 시간 초과는 SpikeDown"""
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode("utf-8"), method="POST",
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers, _json(r.read())
    except urllib.error.HTTPError as e:
        try:
            raw = e.read()
        except (OSError, http.client.HTTPException):
            raw = b""
        return e.code, e.headers, _json(raw)
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, http.client.HTTPException) as e:
        raise SpikeDown(f"{url}: {e}") from e


class McpClient:
    """MCP 서버 (Streamable HTTP). 세션을 한 번 열어 두고 다시 쓴다. 서버를 다시 켜서 세션을 모르면 한 번 다시 연다"""

    def __init__(self, url=MCP_URL, key=KEY, timeout=2.0):
        self.url, self.key, self.timeout = url, key, timeout
        self.session = None
        self.lock = threading.Lock()

    def _headers(self, session=None):
        h = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
             "Accept": "application/json, text/event-stream"}
        if session:
            h.update({"Mcp-Session-Id": session, "MCP-Protocol-Version": PROTOCOL})
        return h

    def _start(self):
        status, headers, out = _post(self.url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "comics-web", "version": "1"}}},
            self._headers(), self.timeout)
        session = headers.get("mcp-session-id") if status == 200 else None
        if not session:
            raise SpikeDown(f"MCP 서버가 세션을 열지 않음 (HTTP {status})")
        _post(self.url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, self._headers(session),
              self.timeout)
        return session

    def call(self, name, arguments):
        """도구의 결과(structuredContent). 도구 오류는 SpikeToolError, 닿지 않으면 SpikeDown"""
        for attempt in range(2):
            with self.lock:
                if self.session is None:
                    self.session = self._start()
                session = self.session
            status, _, out = _post(self.url, {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "tools/call",
                                              "params": {"name": name, "arguments": arguments}},
                                   self._headers(session), self.timeout)
            if status in (400, 404) and attempt == 0:      # 세션을 모름 (서버를 다시 켬): 다시 연다
                with self.lock:
                    if self.session == session:
                        self.session = None
                continue
            out = out if isinstance(out, dict) else {}
            result = out.get("result")
            if status != 200 or not isinstance(result, dict):
                raise SpikeDown(f"MCP 서버 HTTP {status}: {out.get('error')}")
            if result.get("isError"):
                raise SpikeToolError(" ".join(c.get("text", "") for c in result.get("content") or []
                                              if isinstance(c, dict)))
            if not isinstance(result.get("structuredContent"), dict):
                raise SpikeDown("MCP 서버의 답에 structuredContent가 없음")
            return result["structuredContent"]
        raise SpikeDown("MCP 서버의 세션을 열 수 없음")


def _ints(value):
    """A2A의 데이터 조각은 수를 모두 실수로 보낸다 (1 → 1.0): 정수였던 것은 정수로"""
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_ints(v) for v in value]
    if isinstance(value, dict):
        return {k: _ints(v) for k, v in value.items()}
    return value


class AgentReply:
    def __init__(self, state, text, data, context_id, task_id):
        self.state, self.text, self.data = state, text, data          # state: completed / input_required / ...
        self.context_id, self.task_id = context_id, task_id


class AgentClient:
    """A2A 추천 에이전트 (명세 1.0, JSON-RPC SendMessage)"""

    STATES = {"TASK_STATE_COMPLETED": "completed", "TASK_STATE_INPUT_REQUIRED": "input_required",
              "TASK_STATE_FAILED": "failed", "TASK_STATE_REJECTED": "rejected"}

    def __init__(self, url=AGENT_URL, key=KEY, timeout=35.0):
        self.url, self.key, self.timeout = url.rstrip("/") + "/", key, timeout

    def send(self, text, data=None, context_id=None, task_id=None):
        """손님의 말(text)과 참고 데이터(data)를 보내고 AgentReply. 닿지 않으면 SpikeDown"""
        parts = [{"text": text}] + ([{"data": data}] if data else [])
        message = {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": parts}
        if context_id:
            message["contextId"] = context_id
        if task_id:
            message["taskId"] = task_id
        status, _, out = _post(self.url, {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "SendMessage",
                                          "params": {"message": message}},
                               {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json",
                                "A2A-Version": "1.0"}, self.timeout)
        out = out if isinstance(out, dict) else {}
        if status != 200 or "result" not in out:
            raise SpikeDown(f"추천 에이전트 HTTP {status}: {out.get('error')}")
        try:                                        # 모양이 다른 답 (칸이 없음 등)도 닿지 않은 것으로 본다
            task = out["result"]["task"]
            state = self.STATES.get(task["status"]["state"], task["status"]["state"])
            parts = (task["artifacts"][0]["parts"] if state == "completed" and task.get("artifacts")
                     else task["status"].get("message", {}).get("parts", []))
            reply_text = " ".join(p["text"] for p in parts if "text" in p)
            reply_data = next((_ints(p["data"]) for p in parts if "data" in p), {})
            if not isinstance(reply_data, dict):
                reply_data = {}
            return AgentReply(state, reply_text, reply_data, task["contextId"], task["id"])
        except (KeyError, IndexError, TypeError, AttributeError) as e:
            raise SpikeDown(f"추천 에이전트의 답을 읽을 수 없음: {type(e).__name__}: {e}") from e
