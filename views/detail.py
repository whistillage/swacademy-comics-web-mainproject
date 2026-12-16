"""만화 상세: 소개, 서재·리뷰, 비슷한 만화."""
from __future__ import annotations

import html

import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import badge, cover_html, go, grid, stars
from views.store import my_reviews, my_seen, save_review, set_seen


# ---------------------------------------------------------------- 만화 상세
def page_detail():
    iid = ss.item
    if iid not in ctx.ITEMS:
        go("home")
        st.rerun()
    it = ctx.ITEMS[iid]
    left, right = st.columns([1, 3], gap="large")
    with left:
        st.markdown(cover_html(it), unsafe_allow_html=True)
    with right:
        st.markdown(f"## {html.escape(it['title'])}")
        st.markdown(f"**{html.escape(', '.join(it['authors']) or '작가 미상')}**")
        kind = "시리즈" if it["kind"] == "series" else "단행본"
        st.markdown(f"{stars(it)} &nbsp;·&nbsp; 리뷰 {it['n_reviews']:,} &nbsp;·&nbsp; {kind}"
                    + (f" &nbsp;·&nbsp; {it['year']}" if it.get("year") else ""), unsafe_allow_html=True)
        st.markdown("".join(f'<span class="tag">#{html.escape(t)}</span>' for t in it["tags"]),
                    unsafe_allow_html=True)
        if it.get("desc"):
            st.write(it["desc"])
        if ss.user:
            seen = my_seen()
            if iid in seen:
                st.success("내 서재에 있는 만화예요.")
            elif st.button("봤어요 · 내 서재에 추가", type="primary"):
                set_seen(seen + [iid])
                st.rerun()
            mine = my_reviews().get(iid)
            with st.expander("✏️ 리뷰 수정하기" if mine else "✏️ 별점·리뷰 남기기", expanded=not mine):
                with st.form(f"review_{iid}"):
                    stars_in = st.select_slider("별점", options=[1, 2, 3, 4, 5],
                                                value=int(round(mine["rating"])) if mine and mine.get("rating") else 4,
                                                format_func=lambda x: "★" * x)
                    text_in = st.text_area("리뷰", value=mine["text"] if mine else "", max_chars=2000,
                                           placeholder="이 만화 어땠나요?")
                    if st.form_submit_button("리뷰 저장", type="primary"):
                        save_review(iid, stars_in, text_in)
                        st.rerun()
            if mine:
                st.markdown(f'<div class="rv-row"><div><div class="rv-title">내 리뷰 '
                            f'{"★" * int(round(mine["rating"])) if mine.get("rating") else ""}</div>'
                            f'<div class="rv-text">{html.escape(mine.get("text", ""))}</div></div></div>',
                            unsafe_allow_html=True)
        else:
            st.caption("로그인하면 이 만화를 내 서재에 넣고 리뷰를 남길 수 있어요.")
        st.button("← 목록으로", key="back", on_click=go, args=("home",))
    found = ctx.rec.similar(iid, 15)
    st.markdown(f'<div class="section-title">이 만화와 비슷한 만화</div>{badge(found)}', unsafe_allow_html=True)
    have = set(my_seen())
    sims = [i for i in found if i not in have][:10]
    if sims:
        grid(sims, "sim")
    else:
        st.write("비슷한 만화를 찾지 못했어요.")
