"""만화 추천 웹페이지 (실전프로젝트 · comics 도메인)

실행: streamlit run app.py
데이터: data/ 폴더 (깃허브에는 올리지 않음, README 참고)
"""
import html
import json
import os

import time

import streamlit as st

import spike
from chat_agent import ChatAgent
from recommender import DATA_DIR, Recommender

st.set_page_config(page_title="코믹픽 · 만화 추천", page_icon="📚", layout="wide")

GREEN = "#00C35A"
PER_PAGE = 20
USERS_PATH = os.path.join(DATA_DIR, "users.json")

# ---------------------------------------------------------------- 디자인
st.markdown(f"""
<style>
.block-container {{padding-top: 3.2rem; max-width: 1250px;}}
.logo {{font-size: 30px; font-weight: 900; letter-spacing: -1px;}}
.logo span {{color: {GREEN};}}
.card-cover {{width: 100%; aspect-ratio: 3/4; object-fit: cover; border-radius: 4px;
             background: #eee; display: block;}}
.nocover {{width: 100%; aspect-ratio: 3/4; border-radius: 4px; display: flex; align-items: center;
          justify-content: center; text-align: center; padding: 10px; color: white; font-weight: 700;
          font-size: 15px; box-sizing: border-box;}}
.card-title {{font-weight: 700; font-size: 15px; margin-top: 6px; line-height: 1.3;
             overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.card-author {{color: #666; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.card-star {{color: #999; font-size: 13px;}}
.reason {{color: {GREEN}; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.reason-summary {{color: {GREEN}; font-size: 14px; font-weight: 700; margin: 4px 0 8px 0;}}
.pick {{display: flex; gap: 12px; padding: 10px; background: #fff; box-sizing: border-box;}}
/* 챗봇 카드 = 글과 그 '보기' 버튼을 묶은 칸 (st-key-pick_…): 테두리는 칸에, 버튼은 맨 아래 아랫단.
   한 줄의 두 칸은 높이를 같게 (칸을 감싼 Streamlit 블록들도 줄 높이만큼) */
[data-testid="stColumn"]:has([class*="st-key-pick_"]) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has([class*="st-key-pick_"]) > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] {{height: 100%;}}
[class*="st-key-pick_"] {{gap: 0 !important; height: 100%; border: 1px solid #eee; border-radius: 8px;
                         background: #fff; overflow: hidden; justify-content: space-between;}}
[class*="st-key-pick_"] > * {{flex-shrink: 0;}}
[class*="st-key-pick_"] [data-testid="stMarkdown"],
[class*="st-key-pick_"] [data-testid="stMarkdownContainer"] {{margin-bottom: 0 !important;}}
[class*="st-key-pick_"] button {{border-radius: 0 !important; border: none !important;
                                 border-top: 1px solid #f3f3f3 !important;}}
.site-footer {{margin-top: 48px; padding: 22px 0 8px; border-top: 1px solid #eee; color: #888; font-size: 12.5px;
               line-height: 1.7;}}
.site-footer b {{color: #555;}}
.pick img, .pick .nocover {{width: 72px; height: 96px; object-fit: cover; border-radius: 4px; flex: none;
                           background: #ddd;}}
.pick .nocover {{font-size: 9px; padding: 3px;}}
.pick-body {{flex: 1; min-width: 0;}}
.pick-rank {{display: inline-block; background: {GREEN}; color: white; font-size: 11px; font-weight: 800;
            border-radius: 10px; padding: 1px 7px; margin-right: 6px; vertical-align: 1px;}}
.pick-title {{font-weight: 700; font-size: 15px; line-height: 1.3; overflow: hidden; display: -webkit-box;
             -webkit-line-clamp: 2; -webkit-box-orient: vertical;}}
.pick-meta {{color: #888; font-size: 12px; margin: 2px 0 6px 0; overflow: hidden; text-overflow: ellipsis;
            white-space: nowrap;}}
.pick-why {{background: #eef8f0; color: #1d5e33; font-size: 13px; line-height: 1.5; border-radius: 6px;
           padding: 6px 9px;}}
.section-title {{font-size: 22px; font-weight: 800; margin: 10px 0 4px 0;}}
.section-title small {{font-size: 14px; color: #888; font-weight: 400;}}
.rank-row {{display: flex; align-items: center; gap: 12px; padding: 8px 0; border-bottom: 1px solid #f0f0f0;}}
.rank-row img, .rank-row .mini {{width: 56px; height: 72px; object-fit: cover; border-radius: 3px; background: #ddd;}}
.rank-num {{font-size: 20px; font-weight: 800; width: 24px; text-align: center;}}
.rank-title {{font-weight: 700; font-size: 14px;}}
.rank-author {{color: #666; font-size: 12px;}}
.tag {{display: inline-block; background: #f2f2f2; border-radius: 14px; padding: 3px 10px; margin: 2px;
      font-size: 13px;}}
.rv-row {{display: flex; gap: 12px; padding: 10px 0; border-bottom: 1px solid #f0f0f0;}}
.rv-row img, .rv-row .mini {{width: 48px; height: 64px; object-fit: cover; border-radius: 3px; flex: none; background: #ddd;}}
.rv-title {{font-weight: 700; font-size: 14px;}}
.rv-meta {{color: #999; font-size: 12px;}}
.rv-text {{font-size: 13px; color: #333; margin-top: 3px;}}
.mini-cover {{width: 48px; height: 64px; object-fit: cover; border-radius: 3px; flex: none;}}
.rv-row .nocover {{width: 48px; height: 64px; flex: none; font-size: 8px; padding: 2px;}}
.hit {{color: {GREEN}; font-weight: 800; font-size: 13px;}}
.miss {{color: #bbb; font-size: 13px;}}
.source-badge {{display: inline-block; background: #e9fbf1; color: {GREEN}; border-radius: 4px;
               padding: 2px 8px; font-size: 13px; font-weight: 700;}}
.fallback-badge {{display: inline-block; background: #fff3e0; color: #b26a00; border-radius: 4px;
                 padding: 2px 8px; font-size: 13px; font-weight: 700;}}
div.stButton > button {{border-radius: 18px; white-space: nowrap;}}
div.stButton > button p {{white-space: nowrap;}}
div.stButton > button[kind="primary"] {{background: {GREEN}; border-color: {GREEN};}}
</style>
""", unsafe_allow_html=True)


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


def load_users():
    """새 아이디들의 서재·리뷰. 파일이 없거나 깨졌으면 빈 값 (화면이 멈추지 않게)"""
    try:
        with open(USERS_PATH, encoding="utf-8") as f:
            users = json.load(f)
    except (OSError, ValueError):
        return {}
    return users if isinstance(users, dict) else {}


def save_users(users):
    """임시 파일에 다 쓴 뒤 이름을 바꾼다: 쓰다가 끊겨도 users.json 이 반쯤 쓰인 채로 남지 않는다"""
    tmp = USERS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=1)
    os.replace(tmp, USERS_PATH)


ss = st.session_state
ss.setdefault("page", "home")      # home / detail / mine / login
ss.setdefault("item", None)
ss.setdefault("user", None)        # {"id":..., "kind": "new" | "reader"}
ss.setdefault("tag", "전체")
ss.setdefault("sort", "인기순")
ss.setdefault("shown", PER_PAGE)
ss.setdefault("query", "")
ss.setdefault("pm", "전체")
ss.setdefault("px", None)


def go(page, item=None):
    ss.page = page
    ss.item = item


def pick_main():
    ss.tag, ss.px, ss.shown = ss.pm or "전체", None, PER_PAGE


def pick_extra():
    if ss.px:
        ss.tag, ss.pm, ss.shown = ss.px, None, PER_PAGE


def reader_id():
    """학습 데이터의 독자 id (데이터 속 독자로 로그인했을 때만). 새 아이디는 서재로 추천한다"""
    return ss.user["id"] if ss.user and ss.user["kind"] == "reader" else None


def badge(result):
    """추천 목록이 어디서 왔는지: SPiKE 추천이면 초록, 대체 목록이면 주황"""
    cls = "fallback-badge" if result.fallback else "source-badge"
    return f'<span class="{cls}">{html.escape(result.source)}</span>'


def my_seen():
    u = ss.user
    if not u:
        return []
    if u["kind"] == "reader":
        return ss.setdefault("reader_seen", list(rec.readers.get(u["id"], [])))
    return load_users().get(u["id"], {}).get("seen", [])


def set_seen(seen):
    u = ss.user
    if u["kind"] == "reader":       # 데이터 속 독자는 체험용이라 이번 접속에서만 바뀜
        ss.reader_seen = seen
        return
    users = load_users()
    users.setdefault(u["id"], {})["seen"] = seen
    save_users(users)


def my_reviews():
    """{만화 id: {"rating", "text", "ts"}} — 데이터 속 독자는 실제 리뷰 + 이번 접속에서 쓴 리뷰"""
    u = ss.user
    if not u:
        return {}
    if u["kind"] == "reader":
        base = {i: {"rating": r, "text": t, "ts": ts} for i, (r, t, ts) in REVIEWS.get(u["id"], {}).items()}
        base.update(ss.setdefault("reader_reviews", {}))
        return base
    return load_users().get(u["id"], {}).get("reviews", {})


def save_review(iid, rating, text):
    u = ss.user
    review = {"rating": rating, "text": text.strip(), "ts": int(time.time())}
    if u["kind"] == "reader":
        ss.setdefault("reader_reviews", {})[iid] = review
    else:
        users = load_users()
        users.setdefault(u["id"], {}).setdefault("reviews", {})[iid] = review
        save_users(users)
    seen = my_seen()
    if iid not in seen:
        set_seen(seen + [iid])


def delete_review(iid):
    u = ss.user
    if u["kind"] == "reader":
        ss.setdefault("reader_reviews", {}).pop(iid, None)
    else:
        users = load_users()
        users.get(u["id"], {}).get("reviews", {}).pop(iid, None)
        save_users(users)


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
    it = ITEMS[iid]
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
            it = ITEMS[iid]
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
        it = ITEMS[iid]
        img = (f'<img src="{html.escape(it["cover"])}">' if it.get("cover")
               else f'<div class="mini" style="background:{color_of(it["title"])}"></div>')
        rows.append(f'<div class="rank-row">{img}<div class="rank-num">{n}</div><div>'
                    f'<div class="rank-title">{html.escape(it["title"])}</div>'
                    f'<div class="rank-author">{html.escape(", ".join(it["authors"][:2]))}</div></div></div>')
    st.markdown("".join(rows), unsafe_allow_html=True)


# ---------------------------------------------------------------- 맨 위 (로고·검색·로그인)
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


# ---------------------------------------------------------------- 로그인
REASON_BOOKS = (11, 20)     # 추천 이유 시연용 독자의 본 만화 수 (README "SPiKE와의 연결")
REASON_READERS = 100
def page_login():
    st.markdown('<div class="section-title">로그인</div>', unsafe_allow_html=True)
    t1, t2 = st.tabs(["내 아이디로 시작", "데이터 속 독자로 체험"])
    with t1:
        st.caption("아이디만 입력하면 돼요. 처음 쓰는 아이디는 새로 만들어져요. (비밀번호 없는 시연용)")
        uid = st.text_input("아이디", key="login_id", max_chars=20)
        if st.button("시작하기", type="primary") and uid.strip():
            users = load_users()
            is_new = uid.strip() not in users
            users.setdefault(uid.strip(), {"seen": []})
            save_users(users)
            ss.user = {"id": uid.strip(), "kind": "new"}
            go("mine" if is_new else "recs")
            st.rerun()
    with t2:
        eu = EVAL["users"]
        kind = st.radio("어떤 독자로 볼까요", ["추천 이유 보기", "추천 검증"], horizontal=True,
                        captions=[f"본 만화 {REASON_BOOKS[0]}~{REASON_BOOKS[1]}권인 독자 → 챗봇",
                                  "시험 기록을 많이 맞힌 독자 → 추천 검증"])
        if kind == "추천 이유 보기":
            # SPiKE의 추천 이유는 좋아한 작품 하나·둘의 몫이 클 때 나온다. 본 만화가 많으면(검증용 독자는 55권 이상)
            # 몫이 고르게 퍼져 "취향에 가까운" 맥락뿐이라, 이유를 보이는 시연은 기록이 적당한 독자로 한다
            st.caption("SPiKE 모델의 학습 데이터에 있는 독자예요. 챗봇에서 추천을 받으면 카드마다 SPiKE가 고른 "
                       "추천 이유가 붙어요.")
            active = [u for u, seen in rec.readers.items()
                      if REASON_BOOKS[0] <= len(seen) <= REASON_BOOKS[1]][:REASON_READERS]
        else:
            st.caption("굿리즈(Goodreads)에 실제로 리뷰를 남긴 독자예요. SPiKE 모델의 학습 데이터에 있는 독자라 "
                       "독서 기록 그대로 SPiKE 추천을 받아요.")
            # 시연용 독자 300명: 시험 기록을 많이 맞힌 순 (전체 평균은 추천 검증 화면에 함께 표시)
            active = (sorted(eu, key=lambda u: -eu[u]["hits"])
                      or sorted(rec.readers, key=lambda u: -len(rec.readers[u]))[:300])

        def label(u):
            if u in eu:
                return (f"{u[:8]}…  (리뷰 {len(rec.readers.get(u, []))}개 · 시험 기록 {len(eu[u]['test'])}개 중 "
                        f"{eu[u]['hits']}개 맞힘)")
            return f"{u[:8]}…  (본 만화 {len(rec.readers.get(u, []))}개)"
        pick = st.selectbox("독자 선택", active, format_func=label)
        if st.button("이 독자로 보기", type="primary"):
            ss.user = {"id": pick, "kind": "reader"}
            ss.pop("reader_seen", None)
            go("chat" if kind == "추천 이유 보기" else "eval" if pick in eu else "recs")
            st.rerun()


# ---------------------------------------------------------------- 홈 (장르 태그 + 표지 격자 + 인기 순위)
def page_home():
    main, side = st.columns([7, 3], gap="large")
    with main:
        if ss.query:
            ql = ss.query.lower()
            ids = [i for i in rec.order_popular
                   if ql in ITEMS[i]["title"].lower() or any(ql in a.lower() for a in ITEMS[i]["authors"])]
            st.markdown(f'<div class="section-title">"{html.escape(ss.query)}" 검색 결과 '
                        f'<small>총 {len(ids):,}</small></div>', unsafe_allow_html=True)
        else:
            st.pills("장르", ["전체"] + MAIN_TAGS, key="pm", on_change=pick_main, label_visibility="collapsed")
            with st.expander("다른 태그 더보기"):
                st.pills("다른 태그", EXTRA_TAGS, key="px", on_change=pick_extra, label_visibility="collapsed")
            ids = [i for i in rec.order_popular if ss.tag == "전체" or ss.tag in ITEMS[i]["tags"]]
            sorts = ["인기순", "별점순", "최신순"] + (["추천순"] if ss.user else [])
            h1, h2 = st.columns([3, 2])
            h1.markdown(f'<div class="section-title">#{ss.tag} <small>총 {len(ids):,}</small></div>',
                        unsafe_allow_html=True)
            with h2:
                srt = st.radio("정렬", sorts, horizontal=True, label_visibility="collapsed",
                               index=sorts.index(ss.sort) if ss.sort in sorts else 0)
            ss.sort = srt
            if srt == "별점순":
                ids = sorted(ids, key=lambda i: -(ITEMS[i]["rating"] or 0) if ITEMS[i]["n_reviews"] >= 20 else 0)
            elif srt == "최신순":
                ids = sorted(ids, key=lambda i: -(ITEMS[i]["year"] or 0))
            elif srt == "추천순":   # SPiKE: 태그 없음 → 추천 100개 + 인기순, 태그 → 그 태그의 만화에 점수
                ids = rec.rank(ids, my_seen(), reader_id(), whole=ss.tag == "전체")
                st.markdown(badge(ids), unsafe_allow_html=True)
        grid(ids[:ss.shown], "home")
        if len(ids) > ss.shown and st.button("더보기", width="stretch"):
            ss.shown += PER_PAGE
            st.rerun()
    with side:
        ranking("실시간 인기 만화", rec.order_popular[:10] if ss.query or ss.tag == "전체"
                else [i for i in rec.order_popular if ss.tag in ITEMS[i]["tags"]][:10])


# ---------------------------------------------------------------- 추천
def page_recs():
    if not ss.user:
        st.info("로그인하면 내가 본 만화를 바탕으로 아직 안 본 만화를 추천해 드려요.")
        st.button("로그인하러 가기", on_click=go, args=("login",), type="primary")
        return
    seen = my_seen()
    ids = rec.recommend(seen, reader_id(), k=20)
    st.markdown(f'<div class="section-title">나를 위한 추천 만화</div>{badge(ids)}', unsafe_allow_html=True)
    st.caption(f"내가 본 만화 {len(seen)}개를 바탕으로, 아직 보지 않은 만화만 골랐어요.")
    grid(ids, "rec")


# ---------------------------------------------------------------- 내 서재 (본 만화 넣기)
def page_library():
    if not ss.user:
        st.info("로그인하면 내가 본 만화를 넣을 수 있어요.")
        st.button("로그인하러 가기", on_click=go, args=("login",), type="primary")
        return
    seen = my_seen()
    st.markdown(f'<div class="section-title">내 서재 <small>본 만화 {len(seen)}개</small></div>',
                unsafe_allow_html=True)
    if ss.user["kind"] == "reader":
        st.caption("데이터 속 독자의 실제 기록이에요. 여기서 바꾼 내용은 이번 접속에서만 유지돼요.")
    have = set(seen)
    add = st.multiselect("본 만화 추가 (제목을 입력해 찾기)",
                         [i for i in rec.order_popular if i not in have],
                         format_func=lambda i: f'{ITEMS[i]["title"]} — {", ".join(ITEMS[i]["authors"][:1])}',
                         placeholder="예: Naruto, Saga, Watchmen")
    if st.button("서재에 추가", type="primary", disabled=not add):
        set_seen(seen + add)
        st.rerun()
    if not seen:
        st.write("아직 넣은 만화가 없어요. 위에서 본 만화를 3개 이상 넣으면 추천이 정확해져요.")
        st.markdown('<div class="section-title">인기 만화에서 골라 보세요</div>', unsafe_allow_html=True)
        grid(rec.order_popular[:10], "pop")
        return
    recent = seen[::-1][:ss.setdefault("mine_shown", 30)]   # 최근에 넣은 순서로 30개씩
    for r in range(0, len(recent), 5):
        cs = st.columns(5)
        for c, iid in zip(cs, recent[r:r + 5]):
            if iid not in ITEMS:
                continue
            with c:
                st.markdown(cover_html(ITEMS[iid]) +
                            f'<div class="card-title">{html.escape(ITEMS[iid]["title"])}</div>',
                            unsafe_allow_html=True)
                b1, b2 = st.columns(2)
                b1.button("보기", key=f"mine_v_{iid}", on_click=go, args=("detail", iid))
                if b2.button("빼기", key=f"mine_d_{iid}"):
                    set_seen([s for s in seen if s != iid])
                    st.rerun()
    if len(seen) > len(recent) and st.button("서재 더보기", width="stretch"):
        ss.mine_shown += 30
        st.rerun()


# ---------------------------------------------------------------- 만화 상세
def page_detail():
    iid = ss.item
    if iid not in ITEMS:
        go("home")
        st.rerun()
    it = ITEMS[iid]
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
        st.button("← 목록으로", on_click=go, args=("home",))
    found = rec.similar(iid, 15)
    st.markdown(f'<div class="section-title">이 만화와 비슷한 만화</div>{badge(found)}', unsafe_allow_html=True)
    have = set(my_seen())
    sims = [i for i in found if i not in have][:10]
    if sims:
        grid(sims, "sim")
    else:
        st.write("비슷한 만화를 찾지 못했어요.")


# ---------------------------------------------------------------- 추천 검증 (데이터 속 독자)
def review_rows(uid, iids, mark=None):
    rows = []
    for iid in iids:
        it = ITEMS.get(iid)
        if not it:
            continue
        rating, text, ts = REVIEWS.get(uid, {}).get(iid, [None, "", None])
        img = (f'<img src="{html.escape(it["cover"])}">' if it.get("cover")
               else f'<div class="mini" style="background:{color_of(it["title"])}"></div>')
        star = "★" * int(round(rating)) if rating else "별점 없음"
        tag = f'<span class="hit">{mark[iid]}</span> ' if mark and iid in mark else ""
        rows.append(f'<div class="rv-row">{img}<div><div class="rv-title">{tag}{html.escape(it["title"])}</div>'
                    f'<div class="rv-meta">{star} · {html.escape(", ".join(it["authors"][:2]))} · '
                    f'{" ".join("#" + t for t in it["tags"][:4])}</div>'
                    f'<div class="rv-text">{html.escape(text)}</div></div></div>')
    st.markdown("".join(rows) or "없음", unsafe_allow_html=True)


def page_eval():
    eu, sm = EVAL["users"], EVAL["summary"]
    if not ss.user or ss.user["kind"] != "reader" or ss.user["id"] not in eu:
        st.markdown('<div class="section-title">추천 검증</div>', unsafe_allow_html=True)
        st.info("로그인 → '데이터 속 독자로 체험'에서 독자를 고르면, 모델이 학습 때 보지 못한 그 독자의 기록으로 "
                "추천이 맞았는지 볼 수 있어요.")
        st.button("독자 고르러 가기", on_click=go, args=("login",), type="primary")
        return
    uid = ss.user["id"]
    e = eu[uid]
    test = e["test"]
    recs = rec.model_rank(uid, e["train"] + e["valid"], k=sm.get("k", 20))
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


def page_mine():
    if not ss.user:
        st.info("로그인하면 마이페이지에서 내 서재와 내 리뷰를 볼 수 있어요.")
        st.button("로그인하러 가기", on_click=go, args=("login",), type="primary", key="mine_login")
        return
    revs = my_reviews()
    t1, t2 = st.tabs(["📚 내 서재", f"✏️ 내 리뷰 ({len(revs)})"])
    with t1:
        page_library()
    with t2:
        if not revs:
            st.write("아직 쓴 리뷰가 없어요. 만화 상세 화면에서 별점과 리뷰를 남겨 보세요.")
            return
        order = sorted(revs, key=lambda i: -(revs[i].get("ts") or 0))
        for iid in order[:ss.setdefault("rev_shown", 20)]:
            it = ITEMS.get(iid)
            if not it:
                continue
            r = revs[iid]
            c1, c2 = st.columns([8, 2])
            c1.markdown(f'<div class="rv-row">{cover_html(it, "mini-cover")}<div>'
                        f'<div class="rv-title">{html.escape(it["title"])} '
                        f'<span class="hit">{"★" * int(round(r["rating"])) if r.get("rating") else ""}</span></div>'
                        f'<div class="rv-meta">{time.strftime("%Y-%m-%d", time.localtime(r["ts"])) if r.get("ts") else ""}</div>'
                        f'<div class="rv-text">{html.escape(r.get("text", ""))}</div></div></div>',
                        unsafe_allow_html=True)
            c2.button("보기", key=f"rv_v_{iid}", on_click=go, args=("detail", iid))
            if c2.button("삭제", key=f"rv_d_{iid}"):
                delete_review(iid)
                st.rerun()
        if len(order) > ss.rev_shown and st.button("리뷰 더보기", width="stretch"):
            ss.rev_shown += 20
            st.rerun()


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
            r = BOT.reply(q, conv, ss.user, my_seen())
        for kind, iid in r["actions"]:
            seen = my_seen()
            if kind == "add_seen" and ss.user and iid not in seen:
                set_seen(seen + [iid])
        chat.append({"role": "assistant", "text": r["text"], "items": r["items"], "reasons": r["reasons"],
                     "summary": r["summary"], "trace": r["trace"]})
        st.rerun()


{"home": page_home, "recs": page_recs, "mine": page_mine, "detail": page_detail,
 "login": page_login, "eval": page_eval, "chat": page_chat}.get(ss.page, page_home)()

# 모든 화면 맨 아래: 데이터 출처와 학습용 프로젝트 안내 (다른 시연 사이트들과 같게)
st.markdown(
    '<div class="site-footer"><b><span style="color:#00C35A">코믹</span>픽</b> · 만화 추천 학습용 프로젝트<br>'
    '<b>데이터 출처</b> · 굿리즈(Goodreads) 만화·그래픽노블 리뷰 — Mengting Wan, Julian McAuley. "Item Recommendation '
    'on Monotonic Behavior Chains." RecSys 2018 / Mengting Wan, Rishabh Misra, Ndapa Nakashole, Julian McAuley. '
    '"Fine-grained Spoiler Detection from Large-Scale Review Corpora." ACL 2019 (학술용, 재배포하지 않음)<br>'
    '<b>추천 모델</b> · SPiKE (지식 그래프·리뷰 기반 개인화 추천 모델)<br>'
    '실제 판매나 서비스가 이루어지지 않는 시연용 화면이에요.</div>', unsafe_allow_html=True)
