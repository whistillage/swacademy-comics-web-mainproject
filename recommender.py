"""추천 로직 모음.

- 임시 추천(지금): "함께 본 만화" — 실제 리뷰 기록에서 두 만화를 같이 본 독자가 많을수록 가깝다고 봄
- 모델 추천(나중): data/model_recs.csv 가 있으면 데이터 속 독자에게는 SPiKE 결과를 그대로 보여 줌
  형식: user_id,item_id,score  (user_id마다 점수 높은 순으로 여러 줄)
"""
import csv
import json
import os
from collections import defaultdict

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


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
        return [i for i, _ in self.neighbors.get(item_id, []) if i in self.items][:k]

    def recommend(self, seen, user_id=None, k=20):
        """seen: 사용자가 본 만화 목록. 결과: (추천 목록, 추천 출처 설명)"""
        seen_set = set(seen)
        if user_id and user_id in self.model_recs:
            out = [i for i, _ in self.model_recs[user_id] if i not in seen_set and i in self.items]
            return out[:k], "SPiKE 모델 추천"
        if not seen:
            return [i for i in self.order_popular][:k], "인기 만화 (본 만화를 추가하면 맞춤 추천으로 바뀌어요)"
        score = defaultdict(float)
        for s in seen:
            for other, w in self.neighbors.get(s, []):
                if other not in seen_set:
                    score[other] += w
        ranked = sorted(score, key=lambda x: -score[x])
        # 함께 본 기록이 부족하면 인기 만화로 채움
        for i in self.order_popular:
            if len(ranked) >= k:
                break
            if i not in seen_set and i not in score:
                ranked.append(i)
        return ranked[:k], "임시 추천: 내가 본 만화를 함께 본 독자들이 본 만화"

    def why(self, item_id, seen):
        """추천 이유: 내가 본 만화 중 이 만화와 가장 가까운 것"""
        best, best_w = None, 0
        for s in seen:
            for other, w in self.neighbors.get(s, []):
                if other == item_id and w > best_w:
                    best, best_w = s, w
        return self.items[best]["title"] if best else None
