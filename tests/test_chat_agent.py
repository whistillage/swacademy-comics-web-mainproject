"""chat_agent.py: the site's own tools, ask_spike against the fake SPiKE agent, and how the site answers the agent's
questions. The site's Claude is never called (a client without a key)."""
import pytest

import spike
from chat_agent import CHAT_DOWN, SHOW, ChatAgent
from conftest import BASE, CLOSED, IDS, ITEMS


class NoKey:
    api_key = auth_token = credentials = None


def bot(url=BASE):
    items = {it["id"]: dict(it) for it in ITEMS}
    order = [it["id"] for it in sorted(ITEMS, key=lambda x: -x["n_reviews"])]
    return ChatAgent(items, order, spike.AgentClient(url, "spk_comics_test", timeout=5), client=NoKey())


def out():
    return {"text": "", "items": [], "reasons": {}, "summary": None, "actions": [], "trace": []}


def test_without_a_claude_key_the_chatbot_says_it_is_off():
    r = bot().reply("추천해줘", {})
    assert r["text"] == CHAT_DOWN and r["items"] == []


def test_site_search_finds_korean_titles_and_authors():
    b = bot()
    assert b.find_item("나루토 재밌게 봤어") == "c03"
    assert b.search("Author 1")[0] == "c01"
    assert b.find_tag("다크한 판타지 추천") == "판타지" and b.find_tag("연애 만화") == "로맨스"
    assert b.find_tag("요리 만화") is None


@pytest.mark.parametrize("user, seen, sent", [
    ({"id": "r_eval", "kind": "reader"}, IDS[:6], {"n": SHOW, "user_id": "r_eval"}),
    ({"id": "tester", "kind": "new"}, ["c01"], {"n": SHOW, "user_items": ["c01"]}),
    (None, [], {"n": SHOW}),
])
def test_ask_spike_sends_the_basis_and_keeps_the_reasons(fake, user, seen, sent):
    conv, o = {}, out()
    got = bot().ask_spike("추천해줘", conv, user, seen, o)
    assert next((p["data"] for p in fake.calls[-1][1]["parts"] if "data" in p), {}) == sent
    assert o["items"] == IDS[-SHOW:] and o["reasons"]["c25"].startswith("보신") and o["summary"]
    assert got["reason_summary"] == o["summary"] and conv["context_id"] == "ctx1"


def test_ask_spike_when_the_agent_is_down():
    got = bot(CLOSED).ask_spike("추천해줘", {}, None, [], out())
    assert got == {"error": spike.FAIL_TEXT}


def test_the_site_answers_what_it_can():
    b = bot()
    text, data = b.site_answer({"needs": ["candidates"], "conditions": "판타지만"}, [], False)
    assert "#판타지" in text and data["candidates"] == [i for i in IDS if int(i[1:]) % 2]
    text, data = b.site_answer({"needs": ["candidates"], "conditions": "요리"}, [], False)
    assert data == {} and "거를 수 없어요" in text
    assert b.site_answer({"needs": ["user_items"], "mentions": ["나루토"]}, [], False)[1] == {"user_items": ["c03"]}
    assert b.site_answer({"needs": ["user_items"], "mentions": []}, ["c01", "c02"], False)[1] == {"user_items": ["c01", "c02"]}
    assert b.site_answer({"needs": ["user_items"], "mentions": []}, ["c01"], True) == (None, None)    # ask the customer
    assert b.site_answer({"needs": ["clarify"]}, [], False) == (None, None)
