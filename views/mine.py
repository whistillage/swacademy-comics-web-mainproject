"""마이페이지: 내 서재와 내 리뷰."""
from __future__ import annotations

import html
import time

import streamlit as st

from views import ctx
from views.ctx import ss
from views.library import page_library
from views.parts import cover_html, go
from views.store import delete_review, my_reviews


def page_mine():
    if not ss.user:
        st.info("로그인하면 마이페이지에서 내 서재와 내 리뷰를 볼 수 있어요.")
        st.button("로그인하러 가기", on_click=go, args=("login",), type="primary", key="mine_login")
        return
    revs = my_reviews()
    t1, t2 = st.tabs(["📚 내 서재", f"✏️ 내 리뷰 ({len(revs)})"])
    with t1:
        page_library()
    with t2:
        if not revs:
            st.write("아직 쓴 리뷰가 없어요. 만화 상세 화면에서 별점과 리뷰를 남겨 보세요.")
            return
        order = sorted(revs, key=lambda i: -(revs[i].get("ts") or 0))
        for iid in order[:ss.setdefault("rev_shown", 20)]:
            it = ctx.ITEMS.get(iid)
            if not it:
                continue
            r = revs[iid]
            c1, c2 = st.columns([8, 2])
            c1.markdown(f'<div class="rv-row">{cover_html(it, "mini-cover")}<div>'
                        f'<div class="rv-title">{html.escape(it["title"])} '
                        f'<span class="hit">{"★" * int(round(r["rating"])) if r.get("rating") else ""}</span></div>'
                        f'<div class="rv-meta">{time.strftime("%Y-%m-%d", time.localtime(r["ts"])) if r.get("ts") else ""}</div>'
                        f'<div class="rv-text">{html.escape(r.get("text", ""))}</div></div></div>',
                        unsafe_allow_html=True)
            with c2, st.container(key=f"rvbtn_{iid}", horizontal=True, horizontal_alignment="right", gap="small"):
                st.button("보기", key=f"rv_v_{iid}", on_click=go, args=("detail", iid))
                if st.button("삭제", key=f"rv_d_{iid}"):
                    delete_review(iid)
                    st.rerun()
        if len(order) > ss.rev_shown and st.button("리뷰 더보기", key="more_reviews", width="stretch"):
            ss.rev_shown += 20
            st.rerun()
