"""SPiKE 추천 서버 부르기 (표준 라이브러리만 사용)

추천은 사이트 안에서 계산하지 않고 SPiKE 쪽에 묻는다 (「SPiKE 사이트 호출 안내서」).
  - 페이지 추천 (추천 화면, 비슷한 만화, 추천순 정렬, 추천 검증) → MCP 서버의 도구 recommend, score_items
  - 챗봇의 추천 요청 → A2A 추천 에이전트 (손님의 말 + 참고 데이터)

부르는 법 자체는 spike_client.py (mySPiKE-serving 의 원본을 그대로 복사한 것, 고치지 않는다). 여기는 이 사이트의
설정만: 주소, 키, 시간 제한 (페이지 추천은 2초 안에 못 받으면 대체 목록, 챗봇은 35초).

설정 (환경 변수)
  SPIKE_KEY        사이트 접근 키 (spk_comics_…). git에 올리지 않는다
  SPIKE_MCP_URL    MCP 서버 (기본 http://127.0.0.1:9301/mcp)
  SPIKE_AGENT_URL  추천 에이전트 (기본 http://127.0.0.1:9302/)
"""
import os

import spike_client
from spike_client import AgentReply, SpikeDown, SpikeToolError  # noqa: F401  (this site's names for them)
from spike_client import ints as _ints  # noqa: F401

KEY = os.environ.get("SPIKE_KEY", "").strip()
MCP_URL = os.environ.get("SPIKE_MCP_URL", "http://127.0.0.1:9301/mcp")
AGENT_URL = os.environ.get("SPIKE_AGENT_URL", "http://127.0.0.1:9302/")
DOMAIN = "comics"
FAIL_TEXT = "지금은 추천할 수 없어요. 잠시 뒤에 다시 물어봐 주세요."


class McpClient(spike_client.McpClient):
    """MCP 서버. 페이지 추천이라 2초 안에 못 받으면 대체 목록 (SpikeDown)"""

    def __init__(self, url=MCP_URL, key=KEY, timeout=2.0):
        super().__init__(url, key, timeout, client_name="comics-web")


class AgentClient(spike_client.AgentClient):
    """A2A 추천 에이전트 (챗봇)"""

    def __init__(self, url=AGENT_URL, key=KEY, timeout=35.0):
        super().__init__(url, key, timeout)
