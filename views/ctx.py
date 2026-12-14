"""화면들이 같이 쓰는 것.

Streamlit 은 app.py 를 매번 다시 돌리지만 가져온 모듈은 한 번만 읽는다. 그래서 돌 때마다 app.py 가 만드는 것(추천기,
만화 목록, 검증 자료, 챗봇, 태그 목록)은 모듈 변수로 두지 않고 매번 여기에 넣는다 (set_run). 화면은 ctx.rec 처럼 읽는다.
"""
import streamlit as st

PER_PAGE = 20
ss = st.session_state

rec = None            # recommender.Recommender
ITEMS = None          # {만화 id: 정보} (화면에서 숨기는 태그는 뺀 것)
EVAL = None           # 추천 검증 자료
REVIEWS = None        # 데이터 속 독자의 리뷰
BOT = None            # chat_agent.ChatAgent
MAIN_TAGS = None      # 홈의 장르 태그 (정해 둔 순서)
EXTRA_TAGS = None     # 나머지 태그


def set_run(**values):
    globals().update(values)
