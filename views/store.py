"""손님의 서재·리뷰를 읽고 쓴다 (새 아이디는 data/users.json, 데이터 속 독자는 이번 접속에서만)."""
from __future__ import annotations

import json
import os
import time

from recommender import DATA_DIR
from views import ctx
from views.ctx import ss

USERS_PATH = os.path.join(DATA_DIR, "users.json")      # 새 아이디들의 서재·리뷰


def load_users():
    """새 아이디들의 서재·리뷰. 파일이 없거나 깨졌으면 빈 값 (화면이 멈추지 않게)"""
    try:
        with open(USERS_PATH, encoding="utf-8") as f:
            users = json.load(f)
    except (OSError, ValueError):
        return {}
    return users if isinstance(users, dict) else {}


def save_users(users):
    """임시 파일에 다 쓴 뒤 이름을 바꾼다: 쓰다가 끊겨도 users.json 이 반쯤 쓰인 채로 남지 않는다"""
    tmp = USERS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=1)
    os.replace(tmp, USERS_PATH)


def reader_id():
    """학습 데이터의 독자 id (데이터 속 독자로 로그인했을 때만). 새 아이디는 서재로 추천한다"""
    return ss.user["id"] if ss.user and ss.user["kind"] == "reader" else None


def my_seen():
    u = ss.user
    if not u:
        return []
    if u["kind"] == "reader":
        return ss.setdefault("reader_seen", list(ctx.rec.readers.get(u["id"], [])))
    return load_users().get(u["id"], {}).get("seen", [])


def set_seen(seen):
    u = ss.user
    if u["kind"] == "reader":       # 데이터 속 독자는 체험용이라 이번 접속에서만 바뀜
        ss.reader_seen = seen
        return
    users = load_users()
    users.setdefault(u["id"], {})["seen"] = seen
    save_users(users)


def my_reviews():
    """{만화 id: {"rating", "text", "ts"}} — 데이터 속 독자는 실제 리뷰 + 이번 접속에서 쓴 리뷰"""
    u = ss.user
    if not u:
        return {}
    if u["kind"] == "reader":
        base = {i: {"rating": r, "text": t, "ts": ts} for i, (r, t, ts) in ctx.REVIEWS.get(u["id"], {}).items()}
        base.update(ss.setdefault("reader_reviews", {}))
        return base
    return load_users().get(u["id"], {}).get("reviews", {})


def save_review(iid, rating, text):
    u = ss.user
    review = {"rating": rating, "text": text.strip(), "ts": int(time.time())}
    if u["kind"] == "reader":
        ss.setdefault("reader_reviews", {})[iid] = review
    else:
        users = load_users()
        users.setdefault(u["id"], {}).setdefault("reviews", {})[iid] = review
        save_users(users)
    seen = my_seen()
    if iid not in seen:
        set_seen(seen + [iid])


def delete_review(iid):
    u = ss.user
    if u["kind"] == "reader":
        ss.setdefault("reader_reviews", {}).pop(iid, None)
    else:
        users = load_users()
        users.get(u["id"], {}).get("reviews", {}).pop(iid, None)
        save_users(users)
