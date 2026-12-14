"""만화 목록과 추천

추천은 SPiKE 추천 서버(MCP 도구)가 한다: 모델 점수와 후처리 규칙(본 만화 빼기, 같은 작품 빼기·하나만 남기기,
좋아한 작가 올리기)이 모두 그쪽에 있다. 사이트가 하는 것은 인기순뿐이다.
  - 기록이 없는 손님에게 보이는 인기 만화
  - SPiKE 쪽에 닿지 않을 때의 대체 목록 (화면에 "대체 목록"이라고 표시)

기준: 데이터 속 독자는 user_id (학습 데이터의 독자), 새 아이디는 내 서재(user_items, 최근 500개).
학습 데이터에 없는 독자면 서재로 다시 묻는다.
"""
import json
import os

from spike import DOMAIN, McpClient, SpikeDown, SpikeToolError

# 데이터 폴더: COMICS_DATA_DIR (테스트·docker 에서 다른 곳을 쓸 때), 없으면 이 저장소의 data/
DATA_DIR = os.environ.get("COMICS_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MAX_ITEMS, MAX_CANDIDATES, MAX_N = 500, 1000, 100
UNKNOWN_USER = "학습 데이터에 없는 사용자"
FALLBACK = "대체 목록 (인기순) · 지금은 추천 서버에 닿지 않아요"


def _load_json(name, default):
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Result(list):
    """만화 id 목록 + 어디서 왔는지 (source: 화면에 보일 설명, fallback: 대체 목록이면 True)"""

    def __init__(self, ids, source, fallback=False):
        super().__init__(ids)
        self.source, self.fallback = source, fallback


class Recommender:
    def __init__(self, mcp=None):
        items = _load_json("items.json", [])
        self.items = {it["id"]: it for it in items}
        self.order_popular = [it["id"] for it in sorted(items, key=lambda x: -x["n_reviews"])]
        self.readers = _load_json("readers.json", {})       # 데이터 속 독자 -> 본 만화 목록 (시간순)
        self.mcp = mcp or McpClient()

    # ------------------------------------------------------------ SPiKE 부르기
    def _call(self, tool, args, user_id, seen):
        """기준을 붙여 부른다: user_id가 있으면 먼저, 학습 데이터에 없으면 서재로. (결과, 쓴 기준) 또는 (None, None)"""
        if user_id:
            try:
                return self.mcp.call(tool, {**args, "user_id": user_id}), "user_id"
            except SpikeToolError as e:
                if UNKNOWN_USER not in str(e):
                    raise
        if seen:
            return self.mcp.call(tool, {**args, "user_items": list(seen)[-MAX_ITEMS:]}), "user_items"
        return None, None

    def _popular(self, exclude, k=None):
        skip = set(exclude)
        out = [i for i in self.order_popular if i not in skip]
        return out if k is None else out[:k]

    def _ids(self, out):
        return [x["item_id"] for x in out["items"] if x["item_id"] in self.items]

    # ------------------------------------------------------------ 화면에서 쓰는 것
    def recommend(self, seen, user_id=None, k=20):
        """나를 위한 추천. user_id는 데이터 속 독자일 때만 준다"""
        try:
            out, basis = self._call("recommend", {"domain": DOMAIN, "n": min(k, MAX_N)}, user_id, seen)
        except (SpikeDown, SpikeToolError):
            return Result(self._popular(seen, k), FALLBACK, fallback=True)
        if out is None:
            return Result(self._popular([], k), "인기 만화 (본 만화를 추가하면 맞춤 추천으로 바뀌어요)")
        why = "내 독서 기록" if basis == "user_id" else f"내 서재의 만화 {min(len(seen), MAX_ITEMS)}개"
        return Result(self._ids(out), f"SPiKE 추천 · {why} 기준")

    def similar(self, item_id, k=10):
        """보고 있는 만화와 비슷한 만화"""
        try:
            out = self.mcp.call("recommend", {"domain": DOMAIN, "viewing_item": item_id, "n": k})
        except (SpikeDown, SpikeToolError):
            return Result(self._popular([item_id], k), FALLBACK, fallback=True)
        return Result(self._ids(out), "SPiKE 추천 · 보고 있는 만화와 가까운 만화")

    def rank(self, ids, seen, user_id=None, whole=False):
        """홈의 추천순: ids(인기순으로 놓인 화면의 만화)를 내 취향 순서로. 본 만화는 뺀다.
        whole(태그 없음): 추천 100개를 앞에, 나머지는 인기순. 태그를 골랐으면 그 태그의 만화를 후보로
        score_items (인기순 앞 1,000개), 나머지는 인기순"""
        have = set(seen)
        rest = [i for i in ids if i not in have]
        try:
            if whole:
                out, _ = self._call("recommend", {"domain": DOMAIN, "n": MAX_N}, user_id, seen)
                top = self._ids(out) if out else []
            else:
                out, _ = self._call("score_items", {"domain": DOMAIN, "candidates": rest[:MAX_CANDIDATES]},
                                    user_id, seen)
                scored = [x for x in (out or {"items": []})["items"] if x["score"] is not None]
                top = [x["item_id"] for x in sorted(scored, key=lambda x: -x["score"])]
        except (SpikeDown, SpikeToolError):
            return Result(rest, FALLBACK, fallback=True)
        if not top:
            return Result(rest, "인기순 (본 만화를 추가하면 추천순으로 바뀌어요)")
        kept = set(top)
        return Result(top + [i for i in rest if i not in kept], "SPiKE 추천순")

    def model_rank(self, user_id, exclude, k=20):
        """추천 검증: 학습 데이터의 독자에게 모델 점수 순서(규칙 없음)로 k개. exclude(학습·검증 기록)를 뺀 모든 만화에
        score_items로 점수를 매긴다 (1,000개씩)"""
        skip = set(exclude)
        cands = [i for i in self.items if i not in skip]
        scored = []
        try:
            for s in range(0, len(cands), MAX_CANDIDATES):
                out = self.mcp.call("score_items", {"domain": DOMAIN, "user_id": user_id,
                                                    "candidates": cands[s:s + MAX_CANDIDATES]})
                scored += [x for x in out["items"] if x["score"] is not None]
        except (SpikeDown, SpikeToolError):
            return Result([], FALLBACK, fallback=True)
        return Result([x["item_id"] for x in sorted(scored, key=lambda x: -x["score"])[:k]], "SPiKE 모델 점수")
