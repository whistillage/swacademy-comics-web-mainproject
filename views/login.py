"""로그인 화면: 내 아이디로 시작 / 데이터 속 독자로 체험."""
from __future__ import annotations

import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import go
from views.store import load_users, save_users


# ---------------------------------------------------------------- 로그인
REASON_BOOKS = (11, 20)     # 추천 이유 시연용 독자의 본 만화 수 (README "SPiKE와의 연결")


REASON_READERS = 100


def page_login():
    with st.container(key="login_box"):                   # 가운데 좁은 칸 (CSS: st-key-login_box)
        login_box()


def login_box():
    st.markdown('<div class="section-title">로그인</div>', unsafe_allow_html=True)
    t1, t2 = st.tabs(["내 아이디로 시작", "데이터 속 독자로 체험"])
    with t1:
        st.caption("아이디만 입력하면 돼요. 처음 쓰는 아이디는 새로 만들어져요. (비밀번호 없는 시연용)")
        uid = st.text_input("아이디", key="login_id", max_chars=20)
        if st.button("시작하기", type="primary") and uid.strip():
            users = load_users()
            is_new = uid.strip() not in users
            users.setdefault(uid.strip(), {"seen": []})
            save_users(users)
            ss.user = {"id": uid.strip(), "kind": "new"}
            go("mine" if is_new else "recs")
            st.rerun()
    with t2:
        eu = ctx.EVAL["users"]
        kind = st.radio("어떤 독자로 볼까요", ["추천 이유 보기", "추천 검증"], horizontal=True,
                        captions=[f"본 만화 {REASON_BOOKS[0]}~{REASON_BOOKS[1]}권인 독자 → 챗봇",
                                  "시험 기록을 많이 맞힌 독자 → 추천 검증"])
        if kind == "추천 이유 보기":
            # SPiKE의 추천 이유는 좋아한 작품 하나·둘의 몫이 클 때 나온다. 본 만화가 많으면(검증용 독자는 55권 이상)
            # 몫이 고르게 퍼져 "취향에 가까운" 맥락뿐이라, 이유를 보이는 시연은 기록이 적당한 독자로 한다
            st.caption("SPiKE 모델의 학습 데이터에 있는 독자예요. 챗봇에서 추천을 받으면 카드마다 SPiKE가 고른 "
                       "추천 이유가 붙어요.")
            active = [u for u, seen in ctx.rec.readers.items()
                      if REASON_BOOKS[0] <= len(seen) <= REASON_BOOKS[1]][:REASON_READERS]
        else:
            st.caption("굿리즈(Goodreads)에 실제로 리뷰를 남긴 독자예요. SPiKE 모델의 학습 데이터에 있는 독자라 "
                       "독서 기록 그대로 SPiKE 추천을 받아요.")
            # 시연용 독자 300명: 시험 기록을 많이 맞힌 순 (전체 평균은 추천 검증 화면에 함께 표시)
            active = (sorted(eu, key=lambda u: -eu[u]["hits"])
                      or sorted(ctx.rec.readers, key=lambda u: -len(ctx.rec.readers[u]))[:300])

        def label(u):
            if u in eu:
                return (f"{u[:8]}…  (리뷰 {len(ctx.rec.readers.get(u, []))}개 · 시험 기록 {len(eu[u]['test'])}개 중 "
                        f"{eu[u]['hits']}개 맞힘)")
            return f"{u[:8]}…  (본 만화 {len(ctx.rec.readers.get(u, []))}개)"
        pick = st.selectbox("독자 선택", active, format_func=label)
        if st.button("이 독자로 보기", type="primary"):
            ss.user = {"id": pick, "kind": "reader"}
            ss.pop("reader_seen", None)
            go("home" if kind == "추천 이유 보기" else "eval" if pick in eu else "recs")
            st.rerun()
