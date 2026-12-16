"""화면 모양(CSS): 모든 화면이 같이 쓴다."""
import streamlit as st

GREEN = "#00C35A"
# 검색 칸 오른쪽의 돋보기 그림
SEARCH = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' fill='none' "
          "stroke='%23555' stroke-width='1.5'%3E%3Ccircle cx='9' cy='9' r='6.2'/%3E%3Cpath d='M13.6 13.6 18 18'/%3E%3C/svg%3E\")")

# 아래 꺾쇠 그림 (장르 펼치기, 챗봇 접기)
DOWN = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' "
        "stroke='%23555' stroke-width='1.7'%3E%3Cpath d='M2.5 5.5 8 11l5.5-5.5'/%3E%3C/svg%3E\")")

CSS = f"""
<style>
.block-container {{padding: 0 2.5rem 3rem; max-width: 1270px;}}
[data-testid="stMain"] {{overflow-x: hidden;}}
[data-testid="stHeader"] {{background: transparent; pointer-events: none;}}
/* 맨 위 두 줄: 화면 끝까지 가는 옅은 선 (::after) */
.st-key-hd_top, .st-key-gnb, .st-key-genre {{position: relative;}}
.st-key-hd_top::after, .st-key-gnb::after, .st-key-genre::after {{content: ""; position: absolute; left: 50%; bottom: 0;
    width: 100vw; margin-left: -50vw; border-bottom: 1px solid #e9ebed; pointer-events: none;}}
.st-key-hd {{margin-top: -1rem; margin-bottom: 20px;}}
.st-key-hd_top {{padding: 20px 0; isolation: isolate;}}
.st-key-hd_top::before {{content: ""; position: absolute; z-index: -1; left: 50%; top: 0; bottom: 0; width: 100vw; margin-left: -50vw;
    background: {GREEN};}}      /* 로고 줄: 화면 끝까지 초록 */
.st-key-hd_top::after {{display: none;}}
.logo {{font-size: 31px; font-weight: 900; letter-spacing: -1.5px; line-height: 40px;}}
.logo {{color: #0b3b22;}}
.logo span {{color: #fff;}}
.hd-name {{font-size: 14px; font-weight: 700; line-height: 20px; white-space: nowrap; max-width: 130px; overflow: hidden;
    text-overflow: ellipsis; padding-right: 14px;}}
.st-key-hd [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
.st-key-hd_top [data-testid="stTextInputRootElement"] {{background: #fff {SEARCH} no-repeat right 14px center; height: 44px; border: none; border-radius: 4px;
    padding-right: 40px;}}
.st-key-hd_top [data-testid="stTextInputField"] {{background: transparent; font-size: 14px;}}
/* 오른쪽 위 (초록 바탕): 이름 | 마이페이지 (흰 글자) 다음에 로그인(흰 칸) 또는 로그아웃(흰 테두리) */
.st-key-hd_user button, .st-key-hd_user button:hover {{min-height: 0; height: 38px; padding: 0 16px; border: none; background: transparent;}}
.st-key-hd_user button p {{font-size: 14px; font-weight: 700; color: #fff;}}
.st-key-hd_user button:hover p, .st-key-util_mine_on button p {{text-decoration: underline; text-underline-offset: 5px;
    text-decoration-thickness: 2px;}}
.st-key-hd_user .st-key-util_login button {{padding: 0 20px; border-radius: 8px; background: #fff; box-shadow: 0 2px 6px rgba(0,60,30,.16);
    transition: background .15s;}}
.st-key-hd_user .st-key-util_login button:hover {{background: #effbf4;}}
.st-key-hd_user .st-key-util_login button p {{color: #00984a;}}
.st-key-hd_user .st-key-util_logout button {{border: 1px solid rgba(255,255,255,.75); border-radius: 8px;}}
.st-key-hd_user .st-key-util_logout button:hover {{background: rgba(255,255,255,.16);}}
.st-key-hd_user .st-key-util_login button p, .st-key-hd_user .st-key-util_logout button p {{text-decoration: none;}}
.hd-name {{color: #fff; border-right: 1px solid rgba(255,255,255,.6); height: 14px; line-height: 14px !important;}}
/* 메뉴: 글자 탭, 지금 화면은 네모난 초록 칸 */
.st-key-gnb button, .st-key-gnb button:hover, .st-key-gnb button:active {{height: 60px; min-width: 120px; padding: 0 32px; border: none;
    border-radius: 0; background: transparent; box-shadow: none;}}
.st-key-gnb button p {{font-size: 17px; font-weight: 800; letter-spacing: -0.3px;}}
.st-key-gnb button[kind="secondary"]:hover p {{color: {GREEN};}}
.st-key-gnb button[kind="primary"], .st-key-gnb button[kind="primary"]:hover {{background: {GREEN};}}
/* 장르: 글자 탭, 고른 장르는 초록 글자와 밑줄 */
.st-key-genre {{margin-top: calc(-1rem - 20px); margin-bottom: 8px; overflow: visible !important; isolation: isolate;}}
.st-key-genre::before {{content: ""; position: absolute; z-index: -1; left: 50%; top: 0; bottom: 0; width: 100vw; margin-left: -50vw;
    background: #f6f7f9;}}      /* 메뉴 줄과 나뉘어 보이게 화면 끝까지 옅은 회색 */
[data-testid="stButtonGroup"] [role="radiogroup"] {{flex-wrap: wrap; justify-content: flex-start; gap: 0; overflow: visible; mask-image: none;}}
button[data-variant="pills"] {{flex: 1 0 auto !important; justify-content: center;}}      /* 줄마다 폭을 꽉 채운다 */
button[data-variant="pills"], button[data-variant="pills"]:hover {{min-height: 0; height: 44px; padding: 0 8px; border: none;
    border-radius: 0; background: transparent !important; box-shadow: none;}}
button[data-variant="pills"] p {{font-size: 14.5px; font-weight: 500; letter-spacing: -0.3px; color: #555;}}
button[data-variant="pills"]:hover p {{color: {GREEN};}}
button[data-variant="pills"][aria-checked="true"] {{box-shadow: inset 0 -2px 0 {GREEN};}}
button[data-variant="pills"][aria-checked="true"] p {{color: {GREEN}; font-weight: 700;}}
@media (max-width: 1150px) {{
    .st-key-gnb button, .st-key-gnb button:hover {{min-width: 0; padding: 0 20px;}}
    button[data-variant="pills"], button[data-variant="pills"]:hover {{padding: 0 3px;}}
    button[data-variant="pills"] p {{font-size: 13.5px;}}
}}
/* 접으면 첫 줄만 보이고, 오른쪽 끝 꺾쇠를 누르면 나머지 태그가 같은 모양으로 이어진다 */
.st-key-genre:has(.st-key-tags_more) [data-testid="stButtonGroup"] {{height: 44px; overflow: hidden;}}
.st-key-genre {{align-items: flex-start !important;}}
[class*="st-key-tags_"] .stButton {{height: 44px; padding: 0; line-height: 0;}}
[class*="st-key-tags_"] button, [class*="st-key-tags_"] button:hover {{width: 44px; height: 44px; min-height: 0; padding: 0; margin: 0;
    border: none; background: {DOWN} no-repeat center;}}
.st-key-tags_less button {{transform: rotate(180deg);}}
[class*="st-key-tags_"] button > div, .st-key-dock_close button > div {{opacity: 0;}}      /* 글자는 화면 낭독기만 읽는다 */
/* 정렬: 점으로 나눈 글자 */
.st-key-sortbar {{row-gap: 0;}}
.st-key-sortbar [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
.st-key-sortbar .section-title {{margin: 0;}}
.st-key-sortbar [role="radiogroup"] {{gap: 0;}}
.st-key-sortbar [data-testid="stRadioOption"] {{padding: 0; margin: 0;}}
.st-key-sortbar [data-testid="stRadioOption"] > div > div:first-child {{display: none;}}
.st-key-sortbar [data-testid="stRadioOption"] p {{font-size: 14px; color: #666;}}
.st-key-sortbar [data-testid="stRadioOption"]:hover p {{color: {GREEN};}}
.st-key-sortbar [data-testid="stRadioOption"][data-selected="true"] p {{color: {GREEN}; font-weight: 700;}}
.st-key-sortbar [role="radiogroup"] > div:not(:first-child)::before {{content: "·"; color: #bbb; margin: 0 6px;}}
.st-key-sortbar [role="radiogroup"] > div {{display: flex; flex-direction: row; align-items: center; margin: 0;}}
/* 카드: 표지와 글 전체가 '보기' 버튼 (투명한 버튼을 위에 덮는다) */
[class*="st-key-card_"] {{position: relative; margin-bottom: 14px;}}
[class*="st-key-card_"] [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
[class*="st-key-card_"] > [data-testid="stElementContainer"]:has(button) {{position: absolute; inset: 0; z-index: 2;}}
[class*="st-key-card_"] .stButton, [class*="st-key-card_"] .stButton button {{width: 100%; height: 100%; opacity: 0;}}
[class*="st-key-card_"] .stButton {{opacity: 1;}}
[class*="st-key-card_"]:hover .card-title, [class*="st-key-card_"]:hover .pick-title {{text-decoration: underline;}}
[class*="st-key-card_"]:hover .card-cover, [class*="st-key-card_"]:hover .nocover {{filter: brightness(.88);}}
[class*="st-key-card_"]:has(button:focus-visible) {{outline: 2px solid {GREEN}; outline-offset: 3px; border-radius: 4px;}}
/* 내 서재: 카드 아래의 작은 '빼기' 버튼 */
[class*="st-key-card_mine_"] {{margin-bottom: -22px;}}
[class*="st-key-mine_d_"] {{margin-bottom: 14px;}}
[class*="st-key-mine_d_"] button {{min-height: 28px; height: 28px; padding: 0 9px; border-radius: 2px;}}
[class*="st-key-mine_d_"] button p, [class*="st-key-rvbtn_"] button p {{font-size: 13px; color: #555;}}
[class*="st-key-rvbtn_"] button {{min-height: 30px; height: 30px; padding: 0 10px; border-radius: 2px;}}
/* 챗봇: 오른쪽 아래에 떠 있는 버튼과 대화창 */
.st-key-dock_button, .st-key-dock {{position: fixed; right: 24px; bottom: 24px; z-index: 100;}}
.st-key-dock_button {{width: auto;}}
.st-key-dock_button button {{height: 56px; padding: 0 22px 0 18px; border-radius: 28px; box-shadow: 0 8px 24px rgba(0,120,60,.3);}}
.st-key-dock_button button p {{font-size: 15px; font-weight: 700;}}
.st-key-dock {{width: min(420px, calc(100vw - 32px)); background: #fff; border: 1px solid #e1e3e5; border-radius: 16px;
    overflow: hidden; box-shadow: 0 12px 40px rgba(20,30,25,.2);}}
.st-key-dock_head {{padding: 8px 10px 8px 18px; border-bottom: 1px solid #eef0f1; flex-wrap: nowrap;}}
.st-key-dock_head [data-testid="stMarkdownContainer"], .st-key-dock_body [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
.st-key-dock_head > [data-testid="stElementContainer"]:first-child {{flex: 1 1 auto;}}
.dock-title {{font-size: 16px; font-weight: 800; letter-spacing: -0.3px;}}
.st-key-dock_head button p {{font-size: 13px; color: #767678;}}
.st-key-dock_close button, .st-key-dock_close button:hover {{width: 40px; height: 40px; padding: 0; overflow: hidden;
    background: {DOWN} no-repeat center;}}
.st-key-dock_body {{padding: 16px; gap: 12px;}}
.me {{width: fit-content; max-width: 80%; margin-left: auto; padding: 9px 13px; background: {GREEN}; color: #fff; font-size: 14px;
    line-height: 1.55; border-radius: 14px 14px 4px 14px;}}
[class*="st-key-bot_"] {{width: fit-content; max-width: 92%; padding: 9px 13px; background: #f3f5f6; border-radius: 14px 14px 14px 4px;}}
[class*="st-key-bot_"] p, [class*="st-key-bot_"] li, .st-key-dock_body [data-testid="stSpinner"] p {{font-size: 14px; line-height: 1.6;}}
[class*="st-key-bot_"] [data-testid="stMarkdownContainer"] > :last-child {{margin-bottom: 0 !important;}}
.st-key-dock_hints button {{min-height: 34px; height: 34px; padding: 0 12px; border-radius: 17px; border-color: #bfe8d0;}}
.st-key-dock_hints button p {{font-size: 13px; color: #1d7a45;}}
[class*="st-key-card_pick_"] {{margin-bottom: 0; border: 1px solid #e1e3e5; border-radius: 10px; overflow: hidden;}}
[class*="st-key-card_pick_"]:hover {{border-color: {GREEN};}}
.st-key-dock [data-testid="stChatInput"] {{margin: 10px 12px 12px; width: calc(100% - 24px);}}
.st-key-dock [data-testid="stExpander"] summary p {{font-size: 12.5px; color: #767678;}}
/* 더보기: 목록 폭의 흰 칸과 아래 화살표 */
[class*="st-key-more_"] button {{height: 48px; background: #fff; border: 1px solid #e1e3e5;}}
[class*="st-key-more_"] button:hover {{background: #f7f8f9; border-color: #d3d5d7;}}
[class*="st-key-more_"] button p {{font-size: 15px; font-weight: 600; color: #333;}}
[class*="st-key-more_"] button p::after {{content: ""; display: inline-block; width: 7px; height: 7px; margin-left: 9px;
    border: solid #888; border-width: 0 1.5px 1.5px 0; transform: translateY(-3px) rotate(45deg);}}
/* 로그인: 가운데 좁은 칸 */
.st-key-login_box {{max-width: 560px; margin: 28px auto 0; padding: 28px 32px 34px; border: 1px solid #e1e3e5; border-radius: 4px;}}
.st-key-login_box .stButton button {{width: 100%; height: 48px;}}
.st-key-login_box .stButton, .st-key-login_box [data-testid="stElementContainer"]:has(> .stButton) {{width: 100%;}}
.st-key-login_box .stButton button p {{font-size: 16px; font-weight: 700;}}
[data-testid="stTab"] p {{font-size: 15px; font-weight: 700;}}
[data-testid="stMetricValue"] {{font-size: 28px; font-weight: 800;}}
[data-testid="stMarkdown"] img {{object-fit: cover !important;}}
.card-cover {{width: 100%; aspect-ratio: 2/3; object-fit: cover; border-radius: 4px;
             background: #eee; display: block;}}
.nocover {{width: 100%; aspect-ratio: 2/3; border-radius: 4px; display: flex; align-items: center;
          justify-content: center; text-align: center; padding: 10px; color: white; font-weight: 700;
          font-size: 15px; box-sizing: border-box;}}
.card-title {{font-weight: 700; font-size: 15px; margin-top: 9px; line-height: 1.4;
             overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.card-author {{color: #666; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.card-star {{color: #999; font-size: 13px;}}
.reason {{color: {GREEN}; font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;}}
.reason-summary {{color: {GREEN}; font-size: 13px; font-weight: 700; line-height: 1.5;}}
.pick {{display: flex; gap: 12px; padding: 10px; background: #fff; box-sizing: border-box;}}
.site-footer {{margin-top: 48px; padding: 22px 0 8px; border-top: 1px solid #eee; color: #888; font-size: 12.5px;
               line-height: 1.7;}}
.site-footer b {{color: #555;}}
.pick img, .pick .nocover {{width: 64px; height: 92px; object-fit: cover; border-radius: 4px; flex: none;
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
.section-title {{font-size: 20px; font-weight: 800; letter-spacing: -0.5px; margin: 10px 0 4px 0;}}
.section-title small {{font-size: 14px; color: #888; font-weight: 400; letter-spacing: 0;}}
.rank-row {{display: flex; align-items: center; gap: 12px; padding: 8px 0; border-bottom: 1px solid #f0f0f0;}}
.rank-row img, .rank-row .mini {{width: 54px; height: 70px; object-fit: cover; border-radius: 4px; background: #ddd; flex: none;}}
.rank-num {{font-size: 18px; font-weight: 800; width: 24px; text-align: center; flex: none;}}
.rank-row:nth-child(-n+3) .rank-num {{color: {GREEN};}}
.rank-text {{min-width: 0;}}
.rank-title {{font-weight: 700; font-size: 14px; line-height: 1.4; overflow: hidden; display: -webkit-box;
             -webkit-line-clamp: 2; -webkit-box-orient: vertical;}}
.rank-author {{color: #666; font-size: 12px;}}
.tag {{display: inline-block; background: #f2f4f5; color: #555; border-radius: 4px; padding: 4px 9px;
      margin: 0 6px 6px 0; font-size: 13px;}}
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
               padding: 2px 8px; margin-bottom: 12px; font-size: 13px; font-weight: 700;}}
.fallback-badge {{display: inline-block; background: #fff3e0; color: #b26a00; border-radius: 4px;
                 padding: 2px 8px; margin-bottom: 12px; font-size: 13px; font-weight: 700;}}
div.stButton > button {{white-space: nowrap;}}
div.stButton > button p {{white-space: nowrap;}}
div.stButton > button[kind="primary"] {{background: {GREEN}; border-color: {GREEN};}}
div.stButton > button[kind="primary"]:disabled {{background: #eceef0; border-color: #eceef0;}}
div.stButton > button[kind="primary"]:disabled p {{color: #999;}}
.st-key-back {{margin-top: 12px;}}
</style>
"""


def three_rows(count: int) -> None:
    """장르 줄을 정확히 세 줄로 나눈다: 1/3, 2/3 자리의 태그 뒤에 폭이 100%인 빈 칸을 끼워 줄을 바꾼다"""
    n = -(-count // 3)
    row = '.st-key-genre [role="radiogroup"]'
    st.html(f"""<style>
{row}::before, {row}::after {{content: ""; flex: 0 0 100%; height: 0;}}
{row}::before {{order: 1;}} {row} > button:nth-of-type(n+{n + 1}) {{order: 2;}}
{row}::after {{order: 3;}} {row} > button:nth-of-type(n+{2 * n + 1}) {{order: 4;}}
</style>""")


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
