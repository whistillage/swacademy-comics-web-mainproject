"""추천 검증 화면의 파일(data/eval_spike.json)을 SPiKE 학습의 나누기로 만든다 (SPiKE 쪽에서 한 번 돌린다)

SPiKE comics 모델은 독자마다 기록을 무작위로 학습 70% · 검증 10% · 시험 20%로 나눠 학습했다. 시험 기록은 모델이
학습 때 보지 않았으므로, 화면은 "학습 기록 → 추천 20개 → 시험 기록을 몇 개 맞혔나"를 보여 준다.
  - 추천 20개는 화면이 SPiKE MCP 서버의 score_items로 실시간으로 매긴다 (모델 점수, 후처리 규칙 없음,
    학습·검증 기록은 뺌). 학습 보고서의 시험 평가와 같은 방식이다
  - 이 파일에는 독자별 학습·시험 기록과, 서빙 묶음의 벡터로 미리 계산한 맞힌 수(독자 목록 정렬용)와 전체 평균을 담는다

  python tools/make_eval_spike.py --prep <mySPiKE/data/comics_v1/prep/v1> --bundle <…/export>
"""
import argparse
import csv
import json
import os
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
K = 20


def read_split(path, users, items):
    """prep의 train/valid/test.txt (줄마다 독자 번호와 상품 번호들) → {독자 id: [상품 id]}"""
    out = {}
    with open(path) as f:
        for line in f:
            nums = line.split()
            if nums:
                out[users[int(nums[0])]] = [items[int(n)] for n in nums[1:]]
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--prep", required=True)
    p.add_argument("--bundle", required=True)
    p.add_argument("--demo", type=int, default=300, help="시연 독자 수 (reviews.json에 리뷰가 있는 독자에서)")
    a = p.parse_args()

    with open(os.path.join(a.prep, "user_list.csv")) as f:
        users = {int(r["user_idx"]): r["user_id"] for r in csv.DictReader(f)}
    with open(os.path.join(a.prep, "item_list.csv")) as f:
        items = {int(r["item_idx"]): r["item_id"] for r in csv.DictReader(f)}
    train = read_split(os.path.join(a.prep, "train.txt"), users, items)
    valid = read_split(os.path.join(a.prep, "valid.txt"), users, items)
    test = read_split(os.path.join(a.prep, "test.txt"), users, items)

    with open(os.path.join(a.bundle, "manifest.json")) as f:
        manifest = json.load(f)
    item_ids = open(os.path.join(a.bundle, "item_ids.txt")).read().split()
    user_ids = open(os.path.join(a.bundle, "user_ids.txt")).read().split()
    dim = manifest.get("dim") or 64
    U = np.fromfile(os.path.join(a.bundle, "user_emb.f32"), dtype="<f4").reshape(len(user_ids), -1)
    V = np.fromfile(os.path.join(a.bundle, "item_emb.f32"), dtype="<f4").reshape(len(item_ids), -1)
    assert U.shape[1] == V.shape[1], (U.shape, V.shape, dim)
    row = {i: n for n, i in enumerate(item_ids)}

    popular = [i for i, _ in Counter(i for v in train.values() for i in v).most_common()]   # 학습 기록의 인기순
    per_user, recalls, recalls_pop, hits_any = {}, [], [], []
    for n, uid in enumerate(user_ids):
        truth = set(test.get(uid, []))
        if not truth:
            continue
        seen = set(train.get(uid, [])) | set(valid.get(uid, []))
        scores = (V @ U[n]).astype(np.float64)
        scores[[row[i] for i in seen if i in row]] = -np.inf
        top = [item_ids[j] for j in np.argsort(-scores, kind="stable")[:K]]
        pop = [i for i in popular if i not in seen][:K]
        hit = len(truth & set(top))
        per_user[uid] = hit
        recalls.append(hit / len(truth))
        recalls_pop.append(len(truth & set(pop)) / len(truth))
        hits_any.append(hit > 0)

    with open(os.path.join(DATA, "readers.json"), encoding="utf-8") as f:
        readers = json.load(f)
    with open(os.path.join(DATA, "reviews.json"), encoding="utf-8") as f:
        reviews = json.load(f)
    demo = [u for u in reviews if u in per_user][:a.demo]
    demo.sort(key=lambda u: -per_user[u])

    def in_time_order(uid, ids):
        order = {i: n for n, i in enumerate(readers.get(uid, []))}
        return sorted(ids, key=lambda i: order.get(i, 10 ** 6))

    summary = {"users": len(recalls), "k": K, "recall": round(float(np.mean(recalls)), 4),
               "recall_pop": round(float(np.mean(recalls_pop)), 4), "hit": round(float(np.mean(hits_any)), 4),
               "model_version": manifest.get("modelVersion"), "split": "학습 70% · 검증 10% · 시험 20% (무작위)"}
    summary["ratio"] = round(summary["recall"] / summary["recall_pop"], 2) if summary["recall_pop"] else None
    out = {"summary": summary, "users": {u: {"train": in_time_order(u, train.get(u, [])),
                                            "valid": in_time_order(u, valid.get(u, [])),
                                            "test": in_time_order(u, test[u]), "hits": per_user[u]} for u in demo}}
    path = os.path.join(DATA, "eval_spike.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"{path}: 시연 독자 {len(demo)}명, 전체 {summary['users']:,}명 Recall@{K} {summary['recall']:.4f} "
          f"(인기순 {summary['recall_pop']:.4f}, ×{summary['ratio']}), 하나라도 맞힘 {summary['hit']:.1%}")


if __name__ == "__main__":
    main()
