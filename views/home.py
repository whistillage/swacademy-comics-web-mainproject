"""홈: 장르 태그, 정렬, 표지 격자, 실시간 인기 만화."""
from __future__ import annotations

import html

import streamlit as st

from views import ctx
from views.ctx import PER_PAGE, ss
from views.parts import badge, grid, pick_extra, pick_main, ranking
from views.store import my_seen, reader_id


# ---------------------------------------------------------------- 홈 (장르 태그 + 표지 격자 + 인기 순위)
def page_home():
    main, side = st.columns([7, 3], gap="large")
    with main:
        if ss.query:
            ql = ss.query.lower()
            ids = [i for i in ctx.rec.order_popular
                   if ql in ctx.ITEMS[i]["title"].lower() or any(ql in a.lower() for a in ctx.ITEMS[i]["authors"])]
            st.markdown(f'<div class="section-title">"{html.escape(ss.query)}" 검색 결과 '
                        f'<small>총 {len(ids):,}</small></div>', unsafe_allow_html=True)
        else:
            st.pills("장르", ["전체"] + ctx.MAIN_TAGS, key="pm", on_change=pick_main, label_visibility="collapsed")
            with st.expander("다른 태그 더보기"):
                st.pills("다른 태그", ctx.EXTRA_TAGS, key="px", on_change=pick_extra, label_visibility="collapsed")
            ids = [i for i in ctx.rec.order_popular if ss.tag == "전체" or ss.tag in ctx.ITEMS[i]["tags"]]
            sorts = ["인기순", "별점순", "최신순"] + (["추천순"] if ss.user else [])
            h1, h2 = st.columns([3, 2])
            h1.markdown(f'<div class="section-title">#{ss.tag} <small>총 {len(ids):,}</small></div>',
                        unsafe_allow_html=True)
            with h2:
                srt = st.radio("정렬", sorts, horizontal=True, label_visibility="collapsed",
                               index=sorts.index(ss.sort) if ss.sort in sorts else 0)
            ss.sort = srt
            if srt == "별점순":
                ids = sorted(ids, key=lambda i: -(ctx.ITEMS[i]["rating"] or 0) if ctx.ITEMS[i]["n_reviews"] >= 20 else 0)
            elif srt == "최신순":
                ids = sorted(ids, key=lambda i: -(ctx.ITEMS[i]["year"] or 0))
            elif srt == "추천순":   # SPiKE: 태그 없음 → 추천 100개 + 인기순, 태그 → 그 태그의 만화에 점수
                ids = ctx.rec.rank(ids, my_seen(), reader_id(), whole=ss.tag == "전체")
                st.markdown(badge(ids), unsafe_allow_html=True)
        grid(ids[:ss.shown], "home")
        if len(ids) > ss.shown and st.button("더보기", width="stretch"):
            ss.shown += PER_PAGE
            st.rerun()
    with side:
        ranking("실시간 인기 만화", ctx.rec.order_popular[:10] if ss.query or ss.tag == "전체"
                else [i for i in ctx.rec.order_popular if ss.tag in ctx.ITEMS[i]["tags"]][:10])
