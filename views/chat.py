"""챗봇 화면 (사이트 Claude, 추천은 SPiKE 에이전트)."""
from __future__ import annotations

import html

import spike
import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import picks
from views.store import my_seen, set_seen


# ---------------------------------------------------------------- 챗봇 (웹사이트 에이전트 ↔ 추천 에이전트, A2A)
def page_chat():
    st.markdown('<div class="section-title">만화 추천 챗봇</div>', unsafe_allow_html=True)
    st.caption(f"챗봇(웹사이트 에이전트, Claude)이 작품 찾기·소개, 장르, 서재는 사이트 데이터로 답하고, 추천은 "
               f"SPiKE 추천 에이전트({spike.AGENT_URL})에게 A2A로 물어봐요. "
               "예: \"나루토 같은 만화 추천해줘\", \"어떤 장르가 있어?\", \"다크판타지 중에 골라줘\", \"Saga 어떤 만화야?\", "
               "\"원피스 봤어\"")
    chat = ss.setdefault("chat", [])
    conv = ss.setdefault("chat_conv", {})           # 추천 에이전트와의 대화 (contextId, 되묻기 중인 작업)
    for n, m in enumerate(chat):
        with st.chat_message(m["role"]):
            st.markdown(m["text"])
            if m.get("items"):
                if m.get("summary"):                # SPiKE의 이유 요약과 카드마다의 이유는 받은 그대로 (코드로)
                    st.markdown(f'<div class="reason-summary">💡 {html.escape(m["summary"])}</div>',
                                unsafe_allow_html=True)
                picks(m["items"], f"chat{n}", m.get("reasons") or {})
            if m.get("trace"):
                with st.expander("🔗 챗봇이 부른 도구 보기 (사이트 도구, A2A 추천 에이전트)"):
                    st.json(m["trace"])
    q = st.chat_input("만화에 대해 물어보세요")
    if q:
        chat.append({"role": "user", "text": q})
        with st.spinner("추천을 찾고 있어요…"):
            r = ctx.BOT.reply(q, conv, ss.user, my_seen())
        for kind, iid in r["actions"]:
            seen = my_seen()
            if kind == "add_seen" and ss.user and iid not in seen:
                set_seen(seen + [iid])
        chat.append({"role": "assistant", "text": r["text"], "items": r["items"], "reasons": r["reasons"],
                     "summary": r["summary"], "trace": r["trace"]})
        st.rerun()
