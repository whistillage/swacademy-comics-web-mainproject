"""화면 모양(CSS): 모든 화면이 같이 쓴다."""
import streamlit as st

GREEN = "#00C35A"

CSS = f"""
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
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
