"""홈: 장르 태그, 정렬, 표지 격자, 실시간 인기 만화."""
from __future__ import annotations

import html

import streamlit as st

from views import ctx, style
from views.ctx import PER_PAGE, ss
from views.parts import badge, grid, pick_tag, ranking, toggle_tags
from views.store import my_seen, reader_id


# ---------------------------------------------------------------- 홈 (장르 태그 + 표지 격자 + 인기 순위)
def page_home():
    if not ss.query:
        tags = ["전체"] + ctx.MAIN_TAGS + ctx.EXTRA_TAGS
        style.three_rows(len(tags))
        with st.container(key="genre", horizontal=True, wrap=False, gap=None):         # 메뉴 바로 아랫줄: 장르 (CSS: st-key-genre)
            ss.pm = ss.tag                               # 다른 화면에 다녀와도 고른 장르에 밑줄이 남게
            st.pills("장르", tags, key="pm", on_change=pick_tag,
                     label_visibility="collapsed", width="stretch")
            # 접으면 첫 줄만, 펼치면 나머지 태그가 같은 모양으로 이어진다 (CSS 가 버튼의 key 로 구분)
            st.button("태그 접기" if ss.tags_open else "태그 더보기", on_click=toggle_tags,
                      key="tags_less" if ss.tags_open else "tags_more")
    main, side = st.columns([7, 3], gap="large")
    with main:
        if ss.query:
            ql = ss.query.lower()
            ids = [i for i in ctx.rec.order_popular
                   if ql in ctx.ITEMS[i]["title"].lower() or any(ql in a.lower() for a in ctx.ITEMS[i]["authors"])]
            st.markdown(f'<div class="section-title">"{html.escape(ss.query)}" 검색 결과 '
                        f'<small>총 {len(ids):,}</small></div>', unsafe_allow_html=True)
        else:
            ids = [i for i in ctx.rec.order_popular if ss.tag == "전체" or ss.tag in ctx.ITEMS[i]["tags"]]
            sorts = ["인기순", "별점순", "최신순"] + (["추천순"] if ss.user else [])
            with st.container(key="sortbar", horizontal=True, vertical_alignment="center", gap="medium"):
                st.markdown(f'<div class="section-title">#{ss.tag} <small>총 {len(ids):,}</small></div>',
                            unsafe_allow_html=True, width="content")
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
        if len(ids) > ss.shown and st.button("더보기", key="more_home", width="stretch"):
            ss.shown += PER_PAGE
            st.rerun()
    with side:
        ranking("실시간 인기 만화", ctx.rec.order_popular[:10] if ss.query or ss.tag == "전체"
                else [i for i in ctx.rec.order_popular if ss.tag in ctx.ITEMS[i]["tags"]][:10])
