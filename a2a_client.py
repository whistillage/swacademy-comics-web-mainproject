"""A2A 클라이언트: 웹사이트 에이전트가 추천 에이전트에게 말을 거는 부분 (표준 라이브러리만 사용)"""
import json
import urllib.request
import uuid


class A2AClient:
    def __init__(self, base_url, timeout=10):
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self._card = None

    def card(self):
        """상대 에이전트의 소개 카드(무엇을 할 수 있는지)"""
        if self._card is None:
            with urllib.request.urlopen(self.base_url + ".well-known/agent-card.json", timeout=self.timeout) as r:
                self._card = json.loads(r.read().decode("utf-8"))
        return self._card

    def send(self, data, text="", context_id=None):
        """data(dict)와 text를 담은 메시지를 보내고, 답장의 (text, data)를 돌려줌"""
        parts = []
        if text:
            parts.append({"kind": "text", "text": text})
        parts.append({"kind": "data", "data": data})
        payload = {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "message/send",
                   "params": {"message": {"role": "user", "messageId": str(uuid.uuid4()),
                                          "contextId": context_id or str(uuid.uuid4()), "parts": parts}}}
        req = urllib.request.Request(self.card().get("url") or self.base_url,
                                     data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            resp = json.loads(r.read().decode("utf-8"))
        if "error" in resp:
            raise RuntimeError(resp["error"].get("message"))
        result = resp["result"]
        # 답장은 message 이거나 task(artifacts 안에 parts)일 수 있음
        parts = result.get("parts") or [p for a in result.get("artifacts", []) for p in a.get("parts", [])]
        out_text = " ".join(p.get("text", "") for p in parts if p.get("kind") == "text")
        out_data = {}
        for p in parts:
            if p.get("kind") == "data":
                out_data.update(p.get("data", {}))
        return out_text, out_data
