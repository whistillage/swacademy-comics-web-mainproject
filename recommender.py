"""추천 로직 모음.

- 임시 추천(지금): "함께 본 만화" — 실제 리뷰 기록에서 두 만화를 같이 본 독자가 많을수록 가깝다고 봄
- 모델 추천(나중): data/model_recs.csv 가 있으면 데이터 속 독자에게는 SPiKE 결과를 그대로 보여 줌
  형식: user_id,item_id,score  (user_id마다 점수 높은 순으로 여러 줄)
"""
import csv
import json
import os
import re
from collections import defaultdict

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# 후처리 규칙: 같은 작품의 다른 판(합본·디럭스판 등)은 '본 것'으로 보고, 목록에도 하나만 남김
#   같은 작품의 다른 판 = 제목 앞부분(':' '(' 앞)이 같고, 글·그림 작가가 겹치고,
#                        한쪽이 시리즈 이름 그대로이거나 뒷부분에 합본·특별판을 뜻하는 말이 있을 때
#   예: 'Rat Queens' ↔ 'Rat Queens: Deluxe Edition, Volume 1' (같은 작품)
#       'Batman: Year One' ↔ 'Batman: The Killing Joke' (다른 작품이라 그대로 둠)
EDITION_WORDS = re.compile(r"\b(omnibus|deluxe|edition|collection|collected|complete|compendium|library|absolute|"
                           r"vol|volume|volumes|book|books|box|treasury|anthology|tpb|hardcover|part)\b")


def _norm(s):
    return re.sub(r"[^0-9a-z가-힣&]+", " ", s.lower()).strip()


def _base(title):
    return _norm(re.split(r"[:(]", title)[0])


def _load_json(name, default):
    path = os.path.join(DATA_DIR, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Recommender:
    def __init__(self):
        items = _load_json("items.json", [])
        self.items = {it["id"]: it for it in items}
        self.order_popular = [it["id"] for it in sorted(items, key=lambda x: -x["n_reviews"])]
        self.neighbors = _load_json("neighbors.json", {})   # item -> [[other_item, score], ...]
        self.readers = _load_json("readers.json", {})       # 데이터 속 독자 -> 본 만화 목록
        self.model_recs = self._load_model_recs()
        self.base = {iid: _base(it["title"]) for iid, it in self.items.items()}
        self.by_base = defaultdict(list)
        for iid, b in self.base.items():
            self.by_base[b].append(iid)

    # ------------------------------------------------------------ 후처리
    def same_work(self, a, b):
        """a, b가 같은 작품의 다른 판인지"""
        A, B = self.items[a], self.items[b]
        if a == b:
            return True
        if self.base[a] != self.base[b] or not set(A["authors"]) & set(B["authors"]):
            return False
        base = self.base[a]
        ra, rb = _norm(A["title"])[len(base):].strip(), _norm(B["title"])[len(base):].strip()
        return ra == "" or rb == "" or bool(EDITION_WORDS.search(ra)) or bool(EDITION_WORDS.search(rb))

    def postprocess(self, ranked, seen):
        """본 작품의 다른 판 빼기 + 목록 안에서 같은 작품은 하나만"""
        blocked = set(seen)
        for s in seen:
            if s in self.items:
                blocked.update(j for j in self.by_base[self.base[s]] if self.same_work(s, j))
        out, kept = [], defaultdict(list)   # kept: 제목 앞부분 → 이미 넣은 만화
        for i in ranked:
            if i in blocked or i not in self.items:
                continue
            b = self.base[i]
            if any(self.same_work(i, j) for j in kept[b]):
                continue
            kept[b].append(i)
            out.append(i)
        return out

    def _load_model_recs(self):
        path = os.path.join(DATA_DIR, "model_recs.csv")
        recs = defaultdict(list)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    recs[row["user_id"]].append((row["item_id"], float(row.get("score") or 0)))
            for u in recs:
                recs[u].sort(key=lambda x: -x[1])
        return recs

    @property
    def has_model(self):
        return bool(self.model_recs)

    def similar(self, item_id, k=10):
        """이 만화를 본 독자들이 함께 본 만화"""
        cand = [i for i, _ in self.neighbors.get(item_id, []) if i in self.items]
        return self.postprocess(cand, [item_id])[:k]

    def recommend(self, seen, user_id=None, k=20):
        """seen: 사용자가 본 만화 목록. 결과: (추천 목록, 추천 출처 설명)"""
        seen_set = set(seen)
        if user_id and user_id in self.model_recs:
            out = self.postprocess([i for i, _ in self.model_recs[user_id]], seen)
            return out[:k], "SPiKE 모델 추천"
        if not seen:
            return self.postprocess(self.order_popular, [])[:k], "인기 만화 (본 만화를 추가하면 맞춤 추천으로 바뀌어요)"
        score = defaultdict(float)
        for s in seen:
            for other, w in self.neighbors.get(s, []):
                if other not in seen_set:
                    score[other] += w
        ranked = self.postprocess(sorted(score, key=lambda x: -score[x]), seen)
        # 함께 본 기록이 부족하면 인기 만화로 채움
        if len(ranked) < k:
            used = set(ranked)
            ranked += self.postprocess([i for i in self.order_popular if i not in score and i not in used],
                                       seen + ranked)[:k - len(ranked)]
        return ranked[:k], "임시 추천: 내가 본 만화를 함께 본 독자들이 본 만화"

    def why(self, item_id, seen):
        """추천 이유: 내가 본 만화 중 이 만화와 가장 가까운 것"""
        best, best_w = None, 0
        for s in seen:
            for other, w in self.neighbors.get(s, []):
                if other == item_id and w > best_w:
                    best, best_w = s, w
        return self.items[best]["title"] if best else None
