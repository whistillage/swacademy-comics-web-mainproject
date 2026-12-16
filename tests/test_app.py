"""The whole site, headless (Streamlit AppTest): every page opens without an error, logging in works, and the lists
come from SPiKE or, when it is down, from the popular fallback. The safety net for changing app.py's structure."""
import json
import os

import pytest
from streamlit.testing.v1 import AppTest

from conftest import DATA, ROOT

APP = os.path.join(ROOT, "app.py")


def text(at) -> str:
    return "\n".join(str(m.value) for m in [*at.markdown, *at.caption, *at.info, *at.warning, *at.success, *at.title])


def ok(at):
    assert not at.exception, [e.message for e in at.exception]
    return at


def start():
    at = AppTest.from_file(APP, default_timeout=60)
    return ok(at.run())


def click(at, label, nth=0):
    [b for b in at.button if b.label == label][nth].click().run()
    return ok(at)


def login_reader(at, kind):
    click(at, "로그인")
    [r for r in at.radio if "추천 이유 보기" in r.options][0].set_value(kind).run()
    return click(ok(at), "이 독자로 보기")


def test_every_page_opens_for_a_guest():
    at = start()
    assert "#전체" in text(at) and "실시간 인기 만화" in text(at)
    for label, expect in [("추천", "로그인하면"), ("챗봇", "만화 추천 챗봇"), ("마이페이지", "로그인하면"),
                          ("추천 검증", "추천 검증"), ("홈", "실시간 인기 만화")]:
        assert expect in text(click(at, label)), label


def test_a_comic_page_shows_spike_similar_comics():
    at = click(start(), "보기")
    assert "Comic 01" in text(at) and "이 만화와 비슷한 만화" in text(at) and "SPiKE 추천" in text(at)


def test_a_reason_reader_lands_on_home_and_the_chatbot_is_off_without_claude():
    at = login_reader(start(), "추천 이유 보기")
    assert "실시간 인기 만화" in text(at) and "만화 추천 챗봇" not in text(at)      # the chat stays folded
    click(at, "챗봇")
    assert "만화 추천 챗봇" in text(at)
    at.chat_input[0].set_value("내 독서 기록에 맞는 만화 추천해줘").run()
    assert "지금은 챗봇을 쓸 수 없어요" in text(ok(at))


def test_a_reader_gets_spike_lists_and_the_fallback_when_spike_is_down(fake):
    at = login_reader(start(), "추천 이유 보기")
    assert "SPiKE 추천 · 내 독서 기록 기준" in text(click(at, "추천"))
    click(at, "홈")
    [r for r in at.radio if "추천순" in r.options][0].set_value("추천순").run()
    assert "SPiKE 추천순" in text(ok(at))
    fake.mode = "down"
    assert "대체 목록" in text(click(at, "추천"))


def test_a_card_in_the_chatbot_opens_the_comic_and_folds_the_chat():
    at = start()
    at.session_state["chat"] = [{"role": "user", "text": "추천해줘"},
                                {"role": "assistant", "text": "골랐어요.", "items": ["c07"],
                                 "reasons": {"c07": "보신 만화에 가까워요"}, "summary": "", "trace": []}]
    click(at, "챗봇")
    assert "보신 만화에 가까워요" in text(at)
    at.button(key="chat1_c07").click().run()
    assert "## Comic 07" in text(ok(at)) and "만화 추천 챗봇" not in text(at)
    assert "보신 만화에 가까워요" in text(click(at, "챗봇"))          # the talk is still there


def test_the_evaluation_page_for_an_evaluation_reader():
    at = login_reader(start(), "추천 검증")
    page = text(at)
    assert "추천 검증" in page and "SPiKE 모델 점수" in page
    assert [m.label for m in at.metric][0].startswith("시험 기록")


def test_a_new_id_is_saved_and_the_library_takes_comics():
    at = click(start(), "로그인")
    at.text_input[1].set_value("tester").run()                # [0] is the search box at the top
    click(ok(at), "시작하기")
    assert "내 서재" in text(at)
    users = json.load(open(os.path.join(DATA, "users.json"), encoding="utf-8"))
    assert users["tester"] == {"seen": []}
    for label in ("추천", "마이페이지"):
        click(at, label)


@pytest.mark.parametrize("label", ["로그아웃"])
def test_logout_returns_to_a_guest(label):
    at = login_reader(start(), "추천 이유 보기")
    assert "로그인" in [b.label for b in click(at, label).button]
