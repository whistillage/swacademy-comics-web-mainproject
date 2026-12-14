"""추천: SPiKE가 고른 나를 위한 만화."""
from __future__ import annotations

import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import badge, go, grid
from views.store import my_seen, reader_id


# ---------------------------------------------------------------- 추천
def page_recs():
    if not ss.user:
        st.info("로그인하면 내가 본 만화를 바탕으로 아직 안 본 만화를 추천해 드려요.")
        st.button("로그인하러 가기", on_click=go, args=("login",), type="primary")
        return
    seen = my_seen()
    ids = ctx.rec.recommend(seen, reader_id(), k=20)
    st.markdown(f'<div class="section-title">나를 위한 추천 만화</div>{badge(ids)}', unsafe_allow_html=True)
    st.caption(f"내가 본 만화 {len(seen)}개를 바탕으로, 아직 보지 않은 만화만 골랐어요.")
    grid(ids, "rec")
