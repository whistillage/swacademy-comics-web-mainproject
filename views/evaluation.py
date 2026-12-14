"""추천 검증: 학습 때 보지 못한 시험 기록을 추천이 몇 개 맞혔는지."""
from __future__ import annotations

import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import badge, go, grid, review_rows


def page_eval():
    eu, sm = ctx.EVAL["users"], ctx.EVAL["summary"]
    if not ss.user or ss.user["kind"] != "reader" or ss.user["id"] not in eu:
        st.markdown('<div class="section-title">추천 검증</div>', unsafe_allow_html=True)
        st.info("로그인 → '데이터 속 독자로 체험'에서 독자를 고르면, 모델이 학습 때 보지 못한 그 독자의 기록으로 "
                "추천이 맞았는지 볼 수 있어요.")
        st.button("독자 고르러 가기", on_click=go, args=("login",), type="primary")
        return
    uid = ss.user["id"]
    e = eu[uid]
    test = e["test"]
    recs = ctx.rec.model_rank(uid, e["train"] + e["valid"], k=sm.get("k", 20))
    test_set = set(test)
    hits = [i for i in recs if i in test_set]
    st.markdown(f'<div class="section-title">추천 검증 <small>독자 {uid[:8]}…</small></div>{badge(recs)}',
                unsafe_allow_html=True)
    st.caption("SPiKE 모델은 독자마다 기록을 무작위로 학습 70% · 검증 10% · 시험 20%로 나눠 학습했어요. "
               "시험 기록은 모델이 학습 때 보지 못한 만화예요. 학습 기록을 바탕으로 SPiKE가 추천한 20개가 시험 기록을 "
               "몇 개 맞혔는지 확인해요. (모델 점수 순서 그대로이고, 후처리 규칙은 적용하지 않았어요)")
    if recs.fallback:
        st.warning("지금은 추천 서버에 닿지 않아 검증할 수 없어요.")
        return
    m = st.columns(4)
    m[0].metric("시험 기록 (모델이 못 본 만화)", f"{len(test)}개")
    m[1].metric(f"추천 20개 중 맞힘 (재현율 {len(hits) / max(1, len(test)):.0%})", f"{len(hits)}개")
    m[2].metric("검증 기록 (조기 종료용, 추천에서 뺌)", f"{len(e['valid'])}개")
    if sm:
        m[3].metric(f"전체 독자 평균 (Recall@{sm['k']}, {sm['users']:,}명)", f"{sm['recall']:.1%}",
                    f"인기순 {sm['recall_pop']:.1%} 대비 ×{sm['ratio']}")
    t1, t2, t3 = st.tabs([f"① 이 독자의 취향 (학습 기록 {len(e['train'])}개)",
                          f"② 추천 20개 (맞힘 {len(hits)})",
                          f"③ 놓친 만화 ({len(test) - len(hits)})"])
    with t1:
        st.caption("추천의 바탕이 된 기록이에요 (모델이 학습한 기록). 최근에 쓴 리뷰부터 보여요.")
        n = st.slider("보여 줄 개수", 5, max(5, len(e["train"])), min(15, len(e["train"])), key="ev_n")
        review_rows(uid, e["train"][::-1][:n])
    with t2:
        st.caption("✅ 표시는 이 독자의 시험 기록에 있는 만화예요. 맞힌 만화 아래에는 실제 리뷰가 나와요.")
        grid(recs, "ev", {i: "✅ 시험 기록에 있음" for i in hits})
        if hits:
            st.markdown('<div class="section-title">맞힌 만화에 이 독자가 남긴 리뷰</div>', unsafe_allow_html=True)
            review_rows(uid, hits, {i: "✅" for i in hits})
    with t3:
        st.caption("시험 기록에 있지만 추천 20개에 들지 못한 만화예요. 어떤 취향을 놓쳤는지 볼 수 있어요.")
        hit_set = set(hits)
        review_rows(uid, [i for i in test if i not in hit_set])
