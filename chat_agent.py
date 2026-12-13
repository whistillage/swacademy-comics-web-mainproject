"""웹사이트 챗봇 에이전트

사이트가 직접 답하는 말 (규칙)
  - "Saga 어떤 만화야?"   → 작품 소개
  - "원피스 봤어"         → 내 서재에 추가 (로그인 필요)
  - "도움말"              → 쓸 수 있는 말
그 밖의 말(추천 요청 등)은 손님의 말 그대로 SPiKE 추천 에이전트에게 A2A로 보낸다:
  사용자 → [웹사이트 에이전트(이 파일)] → A2A → [SPiKE 추천 에이전트]
참고 데이터: 데이터 속 독자는 user_id, 새 아이디는 내 서재(user_items).

추천 에이전트가 되물으면 (input-required) 사이트가 답한다
  - user_items + mentions (말 속의 작품) → 사이트의 제목 검색으로 찾은 id
  - candidates + conditions (장르 같은 조건) → 그 태그의 만화 (인기순 1,000개까지)
  - 그 밖의 질문 → 손님에게 보이고, 손님의 다음 말을 그 작업의 답으로 보낸다
"""
import re

from spike import FAIL_TEXT, SpikeDown

MAX_ITEMS, MAX_CANDIDATES, MAX_REPLIES = 500, 1000, 3
SHOW = 6                # 챗봇 화면에 보일 개수 (손님이 개수를 말하면 그 수)

TAG_WORDS = {
    "로맨스": ["로맨스", "연애", "사랑", "romance"], "판타지": ["판타지", "fantasy"], "액션": ["액션", "action"],
    "모험": ["모험", "adventure"], "개그": ["개그", "코미디", "웃긴", "웃기는", "유머", "comedy", "humor"],
    "일상": ["일상", "잔잔한", "slice of life"], "스릴러": ["스릴러", "thriller"], "공포": ["공포", "호러", "무서운", "horror"],
    "SF": ["sf", "에스에프", "공상과학", "sci-fi"], "슈퍼히어로": ["슈퍼히어로", "히어로", "superhero"],
    "초자연": ["초자연", "귀신", "supernatural"], "범죄·느와르": ["범죄", "느와르", "crime", "noir"],
    "디스토피아": ["디스토피아", "dystopia"], "좀비": ["좀비", "zombie"], "순정만화": ["순정", "shoujo", "쇼죠"],
    "소년만화": ["소년만화", "소년 만화", "shounen", "소년"], "청년만화": ["청년만화", "seinen"],
    "한국만화": ["한국만화", "한국 만화", "만화", "manhwa"], "마블": ["마블", "marvel"], "DC": ["dc", "디씨"],
    "뱀파이어": ["뱀파이어", "vampire"], "마법": ["마법", "magic"], "전쟁": ["전쟁", "war"], "우정": ["우정"],
    "성장": ["성장"], "가족": ["가족"], "동물": ["동물"], "퀴어": ["퀴어", "lgbt"], "회고록": ["회고록", "자서전", "memoir"],
}
# "한국만화"의 '만화'처럼 너무 흔한 말은 정확히 '한국 만화'일 때만 쓰도록 아래에서 따로 처리
GENERIC_WORDS = {"만화", "소년"}

KO_TITLES = {  # 한국어로 많이 부르는 제목 → 데이터 속 영어 제목
    "나루토": "Naruto", "원피스": "One Piece", "데스노트": "Death Note", "데스 노트": "Death Note",
    "블리치": "Bleach", "진격의 거인": "Attack on Titan", "진격의거인": "Attack on Titan",
    "강철의 연금술사": "Fullmetal Alchemist", "강철의연금술사": "Fullmetal Alchemist", "사가": "Saga",
    "왓치맨": "Watchmen", "페어리테일": "Fairy Tail", "페어리 테일": "Fairy Tail", "원펀맨": "One-Punch Man",
    "드래곤볼": "Dragon Ball", "흑집사": "Black Butler", "바쿠만": "Bakuman", "청의 엑소시스트": "Blue Exorcist",
    "워킹데드": "The Walking Dead", "워킹 데드": "The Walking Dead", "배트맨": "Batman", "스파이더맨": "Ultimate Spider-Man",
    "엑스맨": "X-Men", "샌드맨": "The Sandman", "헬보이": "Hellboy", "요츠바랑": "Yotsuba&!", "나나": "Nana",
    "풀메탈": "Fullmetal Alchemist", "도쿄구울": "Tokyo Ghoul", "도쿄 구울": "Tokyo Ghoul", "베르세르크": "Berserk",
    "아키라": "Akira", "마우스": "Maus", "페르세폴리스": "Persepolis", "니모나": "Nimona", "미즈 마블": "Ms. Marvel",
}
HELP_TEXT = ("이렇게 물어봐 주세요!\n- \"나루토 같은 만화 추천해줘\"\n- \"로맨스 만화 추천해줘\"\n"
             "- \"나한테 맞는 만화 추천해줘\"\n- \"Saga 어떤 만화야?\"\n- \"원피스 봤어\" (내 서재에 추가)")


def _norm(s):
    return re.sub(r"[^0-9a-z가-힣&]+", " ", s.lower()).strip()


class ChatAgent:
    def __init__(self, items, order_popular, agent):
        """items: {id: 만화 정보}, order_popular: 인기순 id, agent: spike.AgentClient"""
        self.items = items
        self.order_popular = order_popular
        self.agent = agent
        by_title = {}
        for iid, it in items.items():
            key = _norm(it["title"])
            if len(key) >= 4 and (key not in by_title or it["n_reviews"] > items[by_title[key]]["n_reviews"]):
                by_title[key] = iid
        self.by_title = by_title
        self.titles_sorted = sorted(by_title, key=len, reverse=True)

    # ------------------------------------------------------------ 사이트의 검색
    def find_item(self, text):
        t = " " + _norm(text) + " "
        for ko, en in sorted(KO_TITLES.items(), key=lambda x: -len(x[0])):
            if ko in text and _norm(en) in self.by_title:
                return self.by_title[_norm(en)]
        for key in self.titles_sorted:          # 긴 제목부터 찾아서 'Saga'가 다른 제목 속에 묻히지 않게
            if f" {key} " in t:
                return self.by_title[key]
        return None

    def find_tag(self, text):
        low = text.lower()
        if "한국 만화" in low or "한국만화" in low or "manhwa" in low:
            return "한국만화"
        for tag, words in TAG_WORDS.items():
            if any(w not in GENERIC_WORDS and w in low for w in words):
                return tag
        return None

    def understand(self, text):
        """사이트가 직접 답할 말인지: "add_seen", "info", "help", 아니면 "agent" (추천 에이전트에게)"""
        item = self.find_item(text)
        if item and re.search(r"(봤어|봤다|읽었어|읽었다|다 봄|완독)", text):
            return "add_seen", item
        if item and re.search(r"(어때|어떤|누가|작가|줄거리|소개|알려|뭐야)", text) \
                and not re.search(r"(추천|비슷|같은|처럼|볼만|볼 만|recommend)", text.lower()):
            return "info", item
        if re.fullmatch(r"\s*(도움말|도움|help|사용법|뭐 할 수 있어\??)\s*", text.lower()):
            return "help", None
        return "agent", None

    # ------------------------------------------------------------ 답하기
    def reply(self, text, conv, user=None, seen=None):
        """text: 손님의 말, conv: 이 손님의 대화 상태 (dict, 화면이 접속마다 둔다), user: 로그인 정보
        ({"id", "kind": "new" | "reader"}) 또는 None, seen: 내 서재.
        결과: {"text", "items": [만화 id], "action": ("add_seen", id) 또는 None, "trace": A2A 기록}"""
        seen = list(seen or [])
        user_id = user["id"] if user and user["kind"] == "reader" else None    # 학습 데이터의 독자만
        out = {"text": "", "items": [], "action": None, "trace": []}
        if conv.get("task_id") is None:             # 에이전트가 손님에게 물은 것이 없으면 사이트가 먼저 본다
            intent, item = self.understand(text)
            if intent == "help":
                out["text"] = HELP_TEXT
                return out
            if intent == "info":
                it = self.items[item]
                tags = " ".join("#" + t for t in it["tags"][:5])
                desc = it.get("desc") or "소개 글이 없어요."
                out["text"] = (f"**{it['title']}** — {', '.join(it['authors'][:3]) or '작가 미상'}\n\n"
                               f"★ {it['rating'] or '-'} · 리뷰 {it['n_reviews']:,}개 {tags}\n\n{desc[:300]}")
                out["items"] = [item]
                return out
            if intent == "add_seen":
                name = self.items[item]["title"]
                if not user:
                    out["text"] = f"**{name}**을(를) 내 서재에 넣으려면 먼저 로그인해 주세요."
                    return out
                out["action"] = ("add_seen", item)
                out["text"] = f"**{name}**을(를) 내 서재에 넣었어요. 이제 추천이 더 정확해져요."
                return out
        return self.ask_agent(text, conv, user_id, seen, out)

    def ask_agent(self, text, conv, user_id, seen, out):
        data = {}
        if conv.get("task_id") is None:             # 새 작업: 기준이 될 참고 데이터
            data["n"] = SHOW
            if user_id:
                data["user_id"] = user_id
            elif seen:
                data["user_items"] = seen[-MAX_ITEMS:]
        elif conv.get("needs") == ["user_items"] and self.find_item(text):    # 손님이 좋아하는 작품을 말함
            data["user_items"] = [self.find_item(text)]
        sent_seen = "user_items" in data
        try:
            for _ in range(MAX_REPLIES + 1):
                r = self.agent.send(text, data, conv.get("context_id"), conv.get("task_id"))
                out["trace"].append({"보낸 메시지": {"text": text, "data": _short(data)},
                                     "받은 메시지": {"state": r.state, "text": r.text, "data": _short(r.data)}})
                conv["context_id"], conv["task_id"], conv["needs"] = r.context_id, None, None
                if r.state != "input_required":
                    break
                text, data = self.site_answer(r.data, seen, sent_seen)
                if text is None:                    # 손님에게 물어야 함: 질문을 보이고 다음 말을 기다린다
                    conv["task_id"], conv["needs"] = r.task_id, r.data.get("needs")
                    out["text"] = r.text
                    return out
                sent_seen = sent_seen or "user_items" in data
                conv["task_id"] = r.task_id
            else:
                out["text"] = FAIL_TEXT
                return out
        except SpikeDown:
            conv["task_id"] = None
            out["text"] = FAIL_TEXT
            return out
        conv["task_id"] = None
        if r.state == "completed":
            out["text"] = r.text
            out["items"] = [x["item_id"] for x in r.data.get("items", []) if x.get("item_id") in self.items]
        else:                                       # failed / rejected
            out["text"] = r.text if r.state == "failed" else FAIL_TEXT
        return out

    def site_answer(self, asked, seen, sent_seen):
        """에이전트의 되묻기에 사이트가 답할 수 있으면 (글, 데이터), 손님에게 물어야 하면 (None, None)"""
        needs = asked.get("needs", [])
        if "candidates" in needs:
            tag = self.find_tag(asked.get("conditions", ""))
            if tag is None:
                return f"사이트에서는 '{asked.get('conditions', '')}' 조건으로 거를 수 없어요. 가진 것으로 답해 주세요.", {}
            cands = [i for i in self.order_popular if tag in self.items[i]["tags"]][:MAX_CANDIDATES]
            return f"#{tag} 태그의 만화 {len(cands)}개 (인기순)", {"candidates": cands}
        if "user_items" in needs:
            found = [i for i in (self.find_item(m) for m in asked.get("mentions", [])) if i]
            if found:
                titles = ", ".join(self.items[i]["title"] for i in found)
                return f"사이트 검색 결과: {titles}", {"user_items": found}
            if asked.get("mentions"):
                return "사이트에서 그 작품을 찾지 못했어요.", {}
            if seen and not sent_seen:
                return f"손님의 서재에 있는 만화 {min(len(seen), MAX_ITEMS)}개예요.", {"user_items": seen[-MAX_ITEMS:]}
        return None, None


def _short(data):
    """기록(화면의 A2A 메시지 보기)용: 긴 목록은 개수만"""
    return {k: (f"{len(v)}개" if isinstance(v, list) and len(v) > 5 else v) for k, v in (data or {}).items()}
