"""맨 위: 로고, 검색, 로그인·로그아웃, 메뉴 버튼."""
import html

import streamlit as st

from views.ctx import PER_PAGE, ss
from views.parts import go


def render() -> None:
    top = st.columns([2.2, 4, 2.2])
    with top[0]:
        st.markdown('<div class="logo"><span>코믹</span>픽</div>', unsafe_allow_html=True)
    with top[1]:
        q = st.text_input("검색", value=ss.query, placeholder="제목/작가로 검색할 수 있습니다.",
                          label_visibility="collapsed")
        if q != ss.query:
            ss.query, ss.shown = q, PER_PAGE
            go("home")
    with top[2]:
        if ss.user:
            label = ss.user["id"] if ss.user["kind"] == "new" else "독자 " + ss.user["id"][:6]
            c1, c2 = st.columns([3, 2])
            c1.markdown(f"👤 **{html.escape(label)}**")
            if c2.button("로그아웃"):
                ss.user = None
                for key in ("reader_seen", "reader_reviews", "chat", "chat_conv"):
                    ss.pop(key, None)
                go("home")
                st.rerun()
        else:
            st.button("로그인", on_click=go, args=("login",), type="primary")

    with st.container(horizontal=True, gap="small"):      # 버튼을 같은 간격으로 한 줄에 (좁은 화면에서는 줄바꿈)
        for label, page in [("홈", "home"), ("추천", "recs"), ("챗봇", "chat"), ("마이페이지", "mine"), ("추천 검증", "eval")]:
            st.button(label, on_click=go, args=(page,), type="primary" if ss.page == page else "secondary")
    st.divider()
