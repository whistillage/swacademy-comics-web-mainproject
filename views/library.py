"""내 서재: 본 만화 넣고 빼기."""
from __future__ import annotations

import html

import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import cover_html, go, grid
from views.store import my_seen, set_seen


# ---------------------------------------------------------------- 내 서재 (본 만화 넣기)
def page_library():
    if not ss.user:
        st.info("로그인하면 내가 본 만화를 넣을 수 있어요.")
        st.button("로그인하러 가기", on_click=go, args=("login",), type="primary")
        return
    seen = my_seen()
    st.markdown(f'<div class="section-title">내 서재 <small>본 만화 {len(seen)}개</small></div>',
                unsafe_allow_html=True)
    if ss.user["kind"] == "reader":
        st.caption("데이터 속 독자의 실제 기록이에요. 여기서 바꾼 내용은 이번 접속에서만 유지돼요.")
    have = set(seen)
    add = st.multiselect("본 만화 추가 (제목을 입력해 찾기)",
                         [i for i in ctx.rec.order_popular if i not in have],
                         format_func=lambda i: f'{ctx.ITEMS[i]["title"]} — {", ".join(ctx.ITEMS[i]["authors"][:1])}',
                         placeholder="예: Naruto, Saga, Watchmen")
    if st.button("서재에 추가", type="primary", disabled=not add):
        set_seen(seen + add)
        st.rerun()
    if not seen:
        st.write("아직 넣은 만화가 없어요. 위에서 본 만화를 3개 이상 넣으면 추천이 정확해져요.")
        st.markdown('<div class="section-title">인기 만화에서 골라 보세요</div>', unsafe_allow_html=True)
        grid(ctx.rec.order_popular[:10], "pop")
        return
    recent = seen[::-1][:ss.setdefault("mine_shown", 30)]   # 최근에 넣은 순서로 30개씩
    for r in range(0, len(recent), 5):
        cs = st.columns(5)
        for c, iid in zip(cs, recent[r:r + 5]):
            if iid not in ctx.ITEMS:
                continue
            with c:
                with st.container(key=f"card_mine_{iid}", gap=None):     # 표지와 제목 전체가 '보기' 버튼 (CSS)
                    st.markdown(cover_html(ctx.ITEMS[iid]) +
                                f'<div class="card-title">{html.escape(ctx.ITEMS[iid]["title"])}</div>',
                                unsafe_allow_html=True)
                    st.button("보기", key=f"mine_v_{iid}", on_click=go, args=("detail", iid), width="stretch")
                if st.button("빼기", key=f"mine_d_{iid}"):
                    set_seen([s for s in seen if s != iid])
                    st.rerun()
    if len(seen) > len(recent) and st.button("서재 더보기", key="more_mine", width="stretch"):
        ss.mine_shown += 30
        st.rerun()
