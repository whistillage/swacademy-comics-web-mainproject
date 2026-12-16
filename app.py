"""만화 추천 웹페이지 (실전프로젝트 · comics 도메인)

실행: streamlit run app.py
데이터: data/ 폴더 (깃허브에는 올리지 않음, README 참고)

이 파일은 매번 도는 순서만 둔다: 데이터 준비 → 맨 위 → 지금 화면 → 바닥글 → 챗봇 창. 화면 하나하나는 views/ 에 있고, 돌 때마다
만들어지는 것(추천기, 만화 목록, 챗봇)은 views/ctx.py 로 넘긴다.
"""
import json
import os

import streamlit as st

import spike
from chat_agent import ChatAgent
from recommender import DATA_DIR, Recommender
from views import ctx, header, style
from views.chat import dock
from views.ctx import PER_PAGE, ss
from views.detail import page_detail
from views.evaluation import page_eval
from views.home import page_home
from views.library import page_library  # noqa: F401  (the mypage shows it)
from views.login import page_login
from views.mine import page_mine
from views.recs import page_recs

st.set_page_config(page_title="코믹픽 · 만화 추천", page_icon="📚", layout="wide")
style.inject()


# ---------------------------------------------------------------- 데이터
@st.cache_resource
def get_rec():
    return Recommender()


rec = get_rec()


@st.cache_resource
def get_eval():
    def load(name, default):
        p = os.path.join(DATA_DIR, name)
        if not os.path.exists(p):
            return default
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return load("eval_spike.json", {"summary": {}, "users": {}}), load("reviews.json", {})


EVAL, REVIEWS = get_eval()


@st.cache_resource
def get_bot():
    return ChatAgent(rec.items, rec.order_popular, spike.AgentClient())


BOT = get_bot()
ITEMS = rec.items
if not ITEMS:
    st.error("data/items.json 이 없어요. README의 '데이터 넣기'를 먼저 해 주세요.")
    st.stop()
if not spike.KEY:
    st.warning("SPiKE 접근 키(환경 변수 SPIKE_KEY)가 없어요. 추천은 대체 목록(인기순)으로 나오고, 챗봇은 추천하지 못해요.")

# 굿리즈의 큰 장르 분류(어린이·역사·전기·논픽션·시)는 부정확한 경우가 많아 화면에서는 숨김 (예: Saga에 #어린이)
HIDE_TAGS = {"어린이", "역사·전기", "논픽션", "시"}
for it in ITEMS.values():
    it["tags"] = [t for t in it["tags"] if t not in HIDE_TAGS]
ALL_TAGS = []
for it in ITEMS.values():
    for t in it["tags"]:
        if t not in ALL_TAGS:
            ALL_TAGS.append(t)
TAG_ORDER = ["로맨스", "판타지", "액션", "모험", "개그", "일상", "스릴러", "공포", "SF", "슈퍼히어로", "초자연",
             "범죄·느와르", "디스토피아", "좀비", "순정만화", "소년만화", "청년만화", "한국만화", "마블", "DC"]
MAIN_TAGS = [t for t in TAG_ORDER if t in ALL_TAGS]
EXTRA_TAGS = sorted(t for t in ALL_TAGS if t not in TAG_ORDER)
ctx.set_run(rec=rec, ITEMS=ITEMS, EVAL=EVAL, REVIEWS=REVIEWS, BOT=BOT, MAIN_TAGS=MAIN_TAGS,
            EXTRA_TAGS=EXTRA_TAGS)


ss.setdefault("page", "home")      # home / detail / mine / login
ss.setdefault("item", None)
ss.setdefault("user", None)        # {"id":..., "kind": "new" | "reader"}
ss.setdefault("tag", "전체")
ss.setdefault("sort", "인기순")
ss.setdefault("shown", PER_PAGE)
ss.setdefault("query", "")
ss.setdefault("tags_open", False)  # 장르 줄을 펼쳤는지
ss.setdefault("chat_open", False)  # 오른쪽 아래 챗봇 창이 열려 있는지


header.render()
ss.drawn = (ss.page, ss.item)      # 지금 그리는 화면 (챗봇 창이 화면이 바뀐 것을 알아챈다)

{"home": page_home, "recs": page_recs, "mine": page_mine, "detail": page_detail,
 "login": page_login, "eval": page_eval}.get(ss.page, page_home)()

# 모든 화면 맨 아래: 데이터 출처와 학습용 프로젝트 안내 (다른 시연 사이트들과 같게)
st.markdown(
    '<div class="site-footer"><b><span style="color:#00C35A">코믹</span>픽</b> · 만화 추천 학습용 프로젝트<br>'
    '<b>데이터 출처</b> · 굿리즈(Goodreads) 만화·그래픽노블 리뷰 — Mengting Wan, Julian McAuley. "Item Recommendation '
    'on Monotonic Behavior Chains." RecSys 2018 / Mengting Wan, Rishabh Misra, Ndapa Nakashole, Julian McAuley. '
    '"Fine-grained Spoiler Detection from Large-Scale Review Corpora." ACL 2019 (학술용, 재배포하지 않음)<br>'
    '<b>추천 모델</b> · SPiKE (지식 그래프·리뷰 기반 개인화 추천 모델)<br>'
    '실제 판매나 서비스가 이루어지지 않는 시연용 화면이에요.</div>', unsafe_allow_html=True)

if ss.page != "login":
    dock()
