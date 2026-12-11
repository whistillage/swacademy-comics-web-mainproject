"""웹사이트 챗봇 에이전트 (규칙형)

사용자의 말을 알아듣고, 추천이 필요하면 A2A로 추천 에이전트에게 물어본 뒤 답을 만들어요.
  사용자 → [웹사이트 에이전트(이 파일)] → A2A → [추천 에이전트(rec_agent.py 또는 태현의 SPiKE 에이전트)]

알아듣는 말 (예시)
  - "나루토 같은 만화 추천해줘"      → 비슷한 만화 (similar)
  - "로맨스 만화 추천해줘"            → 장르 추천 (recommend + tag)
  - "나한테 맞는 만화 추천해줘"       → 개인 추천 (recommend, 로그인 필요)
  - "Saga 어떤 만화야?"               → 작품 소개
  - "원피스 봤어"                     → 내 서재에 추가 (로그인 필요)

나중에 AI(LLM)를 붙이려면 understand() 대신 LLM이 같은 형식의 dict를 만들게 하면 돼요 (아래 llm_understand 참고).
"""
import re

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


def _norm(s):
    return re.sub(r"[^0-9a-z가-힣&]+", " ", s.lower()).strip()


class ChatAgent:
    def __init__(self, items, client, fallback=None):
        """items: {id: 만화 정보}, client: A2AClient(추천 에이전트), fallback: 에이전트가 안 될 때 쓸 함수"""
        self.items = items
        self.client = client
        self.fallback = fallback
        by_title = {}
        for iid, it in items.items():
            key = _norm(it["title"])
            if len(key) >= 4 and (key not in by_title or it["n_reviews"] > items[by_title[key]]["n_reviews"]):
                by_title[key] = iid
        self.by_title = by_title
        self.titles_sorted = sorted(by_title, key=len, reverse=True)

    # ------------------------------------------------------------ 말 알아듣기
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
        """사용자 말 → {"intent", "item", "tag"}"""
        item, tag = self.find_item(text), self.find_tag(text)
        low = text.lower()
        if re.search(r"(봤어|봤다|읽었어|읽었다|다 봄|완독)", text) and item:
            intent = "add_seen"
        elif item and re.search(r"(같은|비슷|처럼|좋아했|재밌게|재미있게|like)", low):
            intent = "similar"
        elif item and re.search(r"(어때|어떤|누가|작가|줄거리|소개|알려|뭐야)", text):
            intent = "info"
        elif tag or re.search(r"(추천|볼만|볼 만|뭐 보|뭘 보|recommend)", low):
            intent = "recommend"
        elif item:
            intent = "similar"
        else:
            intent = "help"
        return {"intent": intent, "item": item, "tag": tag}

    def llm_understand(self, text):
        """(나중에) LLM에게 understand()와 같은 형식의 dict를 만들게 하는 자리. 지금은 규칙형 사용"""
        return None

    # ------------------------------------------------------------ 추천 에이전트에 묻기 (A2A)
    def ask_rec_agent(self, data):
        trace = {"보낸 메시지": data}
        try:
            text, out = self.client.send(data, text="웹사이트 에이전트의 추천 요청")
            trace["받은 메시지"] = {"text": text, "data": out}
            return out.get("items", []), out.get("source", ""), trace
        except Exception as e:  # 추천 에이전트가 꺼져 있으면 웹사이트 안의 추천으로 대신
            trace["오류"] = f"추천 에이전트에 연결 못 함: {e}"
            if self.fallback:
                ids, source = self.fallback(data)
                return [{"id": i} for i in ids], source + " (에이전트 연결 실패로 웹사이트 내부 추천 사용)", trace
            return [], "", trace

    # ------------------------------------------------------------ 답하기
    def reply(self, text, user_id=None, seen=None, k=6):
        """결과: {"text": 답, "items": [만화 id], "action": ("add_seen", id) 또는 None, "trace": A2A 기록}"""
        seen = list(seen or [])
        u = self.llm_understand(text) or self.understand(text)
        intent, item, tag = u["intent"], u["item"], u["tag"]
        name = self.items[item]["title"] if item else None
        out = {"text": "", "items": [], "action": None, "trace": None, "intent": u}

        if intent == "help":
            out["text"] = ("이렇게 물어봐 주세요!\n- \"나루토 같은 만화 추천해줘\"\n- \"로맨스 만화 추천해줘\"\n"
                           "- \"나한테 맞는 만화 추천해줘\" (로그인 필요)\n- \"Saga 어떤 만화야?\"\n- \"원피스 봤어\" (내 서재에 추가)")
            return out
        if intent == "info":
            it = self.items[item]
            tags = " ".join("#" + t for t in it["tags"][:5])
            desc = it.get("desc") or "소개 글이 없어요."
            out["text"] = (f"**{name}** — {', '.join(it['authors'][:3]) or '작가 미상'}\n\n"
                           f"★ {it['rating'] or '-'} · 리뷰 {it['n_reviews']:,}개 {tags}\n\n{desc[:300]}")
            out["items"] = [item]
            return out
        if intent == "add_seen":
            if not user_id:
                out["text"] = f"**{name}**을(를) 내 서재에 넣으려면 먼저 로그인해 주세요."
                return out
            out["action"] = ("add_seen", item)
            out["text"] = f"**{name}**을(를) 내 서재에 넣었어요. 이제 추천이 더 정확해져요."
            return out
        if intent == "similar":
            data = {"skill": "similar", "item_id": item, "k": k, "exclude": seen}
            items, source, trace = self.ask_rec_agent(data)
            out["text"] = f"**{name}**을(를) 본 독자들이 함께 본 만화예요."
        else:  # recommend
            data = {"skill": "recommend", "seen": seen, "user_id": user_id, "k": k}
            if tag:
                data["tag"] = tag
            items, source, trace = self.ask_rec_agent(data)
            who = "내 서재를 바탕으로 고른" if seen else "인기 있는"
            out["text"] = f"{who} {'#' + tag + ' ' if tag else ''}만화예요."
            if not seen and not user_id:
                out["text"] += " 로그인하고 본 만화를 넣으면 맞춤 추천을 해 드려요."
        out["items"] = [x["id"] for x in items if x["id"] in self.items]
        out["trace"] = trace
        if not out["items"]:
            out["text"] = "조건에 맞는 만화를 찾지 못했어요. 다르게 물어봐 주세요."
        elif source:
            out["text"] += f"\n\n_(추천 출처: {source})_"
        return out
