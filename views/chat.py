"""챗봇: 오른쪽 아래 버튼을 누르면 뜨는 대화창 (사이트 Claude, 추천은 SPiKE 에이전트)."""
from __future__ import annotations

import html

import streamlit as st

from views import ctx
from views.ctx import ss
from views.parts import picks
from views.store import my_seen, set_seen

GREETING = "안녕하세요. 좋아하는 작품이나 장르를 말해 주시면 만화를 찾아 드릴게요."
EXAMPLES = ["나루토 같은 만화 추천해줘", "다크판타지 중에 골라줘", "어떤 장르가 있어?"]
READER_EXAMPLE = "내 독서 기록에 맞는 만화 추천해줘"         # 로그인한 손님에게 맨 앞에 보이는 예시


def toggle():
    ss.chat_open = not ss.chat_open


def reset():
    ss.chat, ss.chat_conv = [], {}


def bubble(n, m):
    """말풍선 하나: 손님은 오른쪽 초록, 챗봇은 왼쪽 회색 (추천이면 이유 요약과 카드가 이어진다)"""
    if m["role"] == "user":
        st.markdown(f'<div class="me">{html.escape(m["text"])}</div>', unsafe_allow_html=True)
        return
    with st.container(key=f"bot_{n}"):
        st.markdown(m["text"])
    if m.get("items"):
        if m.get("summary"):                # SPiKE의 이유 요약과 카드마다의 이유는 받은 그대로 (코드로)
            st.markdown(f'<div class="reason-summary">💡 {html.escape(m["summary"])}</div>', unsafe_allow_html=True)
        picks(m["items"], f"chat{n}", m.get("reasons") or {})
    if m.get("trace"):
        with st.expander("🔗 챗봇이 부른 도구 (사이트 도구, A2A 추천 에이전트)"):
            st.json(m["trace"])


def answer(q, chat):
    """질문을 챗봇에 보내고 답을 대화에 넣는다. 서재에 넣은 만화가 있으면 True"""
    r = ctx.BOT.reply(q, ss.setdefault("chat_conv", {}), ss.user, my_seen())     # conv: contextId, 되묻기 중인 작업
    added = False
    for kind, iid in r["actions"]:
        seen = my_seen()
        if kind == "add_seen" and ss.user and iid not in seen:
            set_seen(seen + [iid])
            added = True
    chat.append({"role": "assistant", "text": r["text"], "items": r["items"], "reasons": r["reasons"],
                 "summary": r["summary"], "trace": r["trace"]})
    return added


# ---------------------------------------------------------------- 챗봇 (웹사이트 에이전트 ↔ 추천 에이전트, A2A)
@st.fragment
def dock():
    """모든 화면의 오른쪽 아래에 떠 있다. 따로 도는 조각이라 (fragment) 대화하는 동안 뒤의 화면은 그대로다"""
    if (ss.page, ss.item) != ss.drawn:      # 추천 카드를 눌러 화면이 바뀜 → 조각이 아니라 전체를 다시 그린다
        st.rerun()
    if not ss.chat_open:
        with st.container(key="dock_button"):
            st.button("챗봇", on_click=toggle, type="primary", icon=":material/chat_bubble:")
        return
    chat = ss.setdefault("chat", [])
    with st.container(key="dock", gap=None):
        with st.container(key="dock_head", horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown('<div class="dock-title">만화 추천 챗봇</div>', unsafe_allow_html=True)
            st.button("새 대화", on_click=reset, type="tertiary")
            st.button("접기", on_click=toggle, type="tertiary", key="dock_close")
        body = st.container(key="dock_body", height=460, border=False, autoscroll=True)
        picked = None
        with body:
            bubble("hi", {"role": "assistant", "text": GREETING})
            for n, m in enumerate(chat):
                bubble(n, m)
            if not chat:
                hints = st.empty()
                with hints.container(key="dock_hints", horizontal=True, gap="small"):
                    for text in ([READER_EXAMPLE] if ss.user else []) + EXAMPLES:
                        if st.button(text):
                            picked = text
        q = st.chat_input("만화에 대해 물어보세요") or picked
        if q:
            if not chat:
                hints.empty()
            chat.append({"role": "user", "text": q})
            with body:
                bubble(len(chat) - 1, chat[-1])
                with st.spinner("추천을 찾고 있어요…"):
                    added = answer(q, chat)
                bubble(len(chat) - 1, chat[-1])
            if added:                       # 서재가 바뀌었다 → 뒤의 화면(추천, 내 서재)도 다시 그린다
                st.rerun()
