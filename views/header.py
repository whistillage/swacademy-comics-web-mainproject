"""맨 위: 첫 줄은 로고, 검색, 로그인·마이페이지. 둘째 줄은 메뉴."""
import html

import streamlit as st

from views.ctx import PER_PAGE, ss
from views.parts import go


def render() -> None:
    with st.container(key="hd", gap=None):                # 두 줄(로고·검색·로그인 / 메뉴)이 붙어 있는 맨 위 (CSS: st-key-hd)
        with st.container(key="hd_top"):
            top = st.columns([3, 5, 3], vertical_alignment="center")
        with top[0]:
            st.markdown('<div class="logo"><span>코믹</span>픽</div>', unsafe_allow_html=True)
        with top[1]:
            q = st.text_input("검색", value=ss.query, placeholder="제목/작가로 검색할 수 있습니다.",
                              label_visibility="collapsed")
            if q != ss.query:
                ss.query, ss.shown = q, PER_PAGE
                go("home")
        with top[2], st.container(key="hd_user", horizontal=True, horizontal_alignment="right",
                                  vertical_alignment="center", gap=None):
            if ss.user:
                label = ss.user["id"] if ss.user["kind"] == "new" else "독자 " + ss.user["id"][:6]
                st.markdown(f'<div class="hd-name">{html.escape(label)}</div>', unsafe_allow_html=True, width="content")
            st.button("마이페이지", key="util_mine_on" if ss.page == "mine" else "util_mine", on_click=go, args=("mine",))
            if not ss.user:
                st.button("로그인", key="util_login", on_click=go, args=("login",))
            elif st.button("로그아웃", key="util_logout"):
                ss.user = None
                for key in ("reader_seen", "reader_reviews", "chat", "chat_conv"):
                    ss.pop(key, None)
                go("home")
                st.rerun()

        with st.container(key="gnb", horizontal=True, gap=None):      # 메뉴 줄
            for label, page in [("홈", "home"), ("추천", "recs"), ("추천 검증", "eval")]:
                st.button(label, key=f"nav_{page}", on_click=go, args=(page,),
                          type="primary" if ss.page == page else "secondary")
