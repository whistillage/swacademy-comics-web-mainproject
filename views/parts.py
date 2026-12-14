"""여러 화면이 같이 쓰는 조각: 이동, 표지·별점·카드, 목록 격자, 챗봇의 추천 카드, 순위 줄."""
from __future__ import annotations

import html

import streamlit as st

from views import ctx
from views.ctx import PER_PAGE, ss


def go(page, item=None):
    ss.page = page
    ss.item = item


def pick_main():
    ss.tag, ss.px, ss.shown = ss.pm or "전체", None, PER_PAGE


def pick_extra():
    if ss.px:
        ss.tag, ss.pm, ss.shown = ss.px, None, PER_PAGE


def badge(result):
    """추천 목록이 어디서 왔는지: SPiKE 추천이면 초록, 대체 목록이면 주황"""
    cls = "fallback-badge" if result.fallback else "source-badge"
    return f'<span class="{cls}">{html.escape(result.source)}</span>'


def color_of(text):
    palette = ["#4a6fa5", "#b5485d", "#3d8c6e", "#8a5ab5", "#c27c2c", "#2f7f9e", "#6b6b6b"]
    return palette[sum(map(ord, text)) % len(palette)]


def cover_html(it, cls="card-cover"):
    if it.get("cover"):
        return f'<img class="{cls}" src="{html.escape(it["cover"])}" loading="lazy">'
    return f'<div class="nocover" style="background:{color_of(it["title"])}">{html.escape(it["title"][:40])}</div>'


def stars(it):
    return f'★ {it["rating"]:.2f}' if it.get("rating") else "★ -"


def card(col, iid, key, reason=None):
    it = ctx.ITEMS[iid]
    with col:
        st.markdown(cover_html(it), unsafe_allow_html=True)
        author = ", ".join(it["authors"][:2]) or "작가 미상"
        extra = f'<div class="reason">▶ {html.escape(reason)}</div>' if reason else ""
        st.markdown(f'<div class="card-title" title="{html.escape(it["title"])}">{html.escape(it["title"])}</div>'
                    f'<div class="card-author">{html.escape(author)}</div>'
                    f'<div class="card-star">{stars(it)} · 리뷰 {it["n_reviews"]:,}</div>{extra}',
                    unsafe_allow_html=True)
        st.button("보기", key=key, on_click=go, args=("detail", iid), width="stretch")


def grid(ids, prefix, reasons=None, cols=5):
    for r in range(0, len(ids), cols):
        cs = st.columns(cols)
        for c, iid in zip(cs, ids[r:r + cols]):
            card(c, iid, f"{prefix}_{iid}", (reasons or {}).get(iid))


def picks(ids, prefix, reasons, cols=2):
    """챗봇의 추천 카드: 왼쪽 표지, 오른쪽 순위·제목·작가와 SPiKE의 추천 이유 전체 (받은 그대로)"""
    for r in range(0, len(ids), cols):
        cs = st.columns(cols)
        for n, (c, iid) in enumerate(zip(cs, ids[r:r + cols]), r + 1):
            it = ctx.ITEMS[iid]
            why = reasons.get(iid)
            author = ", ".join(it["authors"][:2]) or "작가 미상"
            with c, st.container(key=f"pick_{prefix}_{iid}"):    # 카드와 버튼 한 덩어리: 버튼이 카드의 아랫단 (CSS)
                st.markdown(
                    f'<div class="pick">{cover_html(it, "mini-cover")}<div class="pick-body">'
                    f'<div class="pick-title"><span class="pick-rank">{n}</span>{html.escape(it["title"])}</div>'
                    f'<div class="pick-meta">{html.escape(author)} · {stars(it)} · 리뷰 {it["n_reviews"]:,}</div>'
                    + (f'<div class="pick-why">{html.escape(why)}</div>' if why else "") + '</div></div>',
                    unsafe_allow_html=True)
                st.button("보기", key=f"{prefix}_{iid}", on_click=go, args=("detail", iid),
                          width="stretch")


def ranking(title, ids):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    rows = []
    for n, iid in enumerate(ids, 1):
        it = ctx.ITEMS[iid]
        img = (f'<img src="{html.escape(it["cover"])}">' if it.get("cover")
               else f'<div class="mini" style="background:{color_of(it["title"])}"></div>')
        rows.append(f'<div class="rank-row">{img}<div class="rank-num">{n}</div><div>'
                    f'<div class="rank-title">{html.escape(it["title"])}</div>'
                    f'<div class="rank-author">{html.escape(", ".join(it["authors"][:2]))}</div></div></div>')
    st.markdown("".join(rows), unsafe_allow_html=True)


# ---------------------------------------------------------------- 추천 검증 (데이터 속 독자)
def review_rows(uid, iids, mark=None):
    rows = []
    for iid in iids:
        it = ctx.ITEMS.get(iid)
        if not it:
            continue
        rating, text, ts = ctx.REVIEWS.get(uid, {}).get(iid, [None, "", None])
        img = (f'<img src="{html.escape(it["cover"])}">' if it.get("cover")
               else f'<div class="mini" style="background:{color_of(it["title"])}"></div>')
        star = "★" * int(round(rating)) if rating else "별점 없음"
        tag = f'<span class="hit">{mark[iid]}</span> ' if mark and iid in mark else ""
        rows.append(f'<div class="rv-row">{img}<div><div class="rv-title">{tag}{html.escape(it["title"])}</div>'
                    f'<div class="rv-meta">{star} · {html.escape(", ".join(it["authors"][:2]))} · '
                    f'{" ".join("#" + t for t in it["tags"][:4])}</div>'
                    f'<div class="rv-text">{html.escape(text)}</div></div></div>')
    st.markdown("".join(rows) or "없음", unsafe_allow_html=True)
