"""recommender.py: SPiKE's lists, and the popular fallback when SPiKE cannot be reached (conftest.py's data)."""
import pytest

import spike
from conftest import BASE, CLOSED, IDS
from recommender import FALLBACK, Recommender


@pytest.fixture
def rec():
    return Recommender(spike.McpClient(BASE + "/mcp", "spk_comics_test", timeout=5))


@pytest.fixture
def rec_down():
    return Recommender(spike.McpClient(CLOSED + "/mcp", "k", timeout=2))


def test_the_data_folder_is_read(rec):
    assert len(rec.items) == 25 and rec.order_popular[:3] == ["c01", "c02", "c03"]
    assert set(rec.readers) == {"r_reason", "r_eval", "r_new"}


def test_a_trained_reader_gets_spike_by_user_id(rec, fake):
    out = rec.recommend(rec.readers["r_eval"], "r_eval", k=5)
    assert list(out) == ["c25", "c24", "c23", "c22", "c21"] and not out.fallback and "독서 기록" in out.source
    assert fake.calls[-1][1]["user_id"] == "r_eval"


def test_an_unknown_reader_is_asked_again_with_the_library(rec, fake):
    out = rec.recommend(["c01", "c02"], "r_new", k=3)
    assert not out.fallback and "서재의 만화 2개" in out.source
    assert [c[1].get("user_id") for c in fake.calls] == ["r_new", None]
    assert fake.calls[-1][1]["user_items"] == ["c01", "c02"]


def test_no_library_and_no_reader_shows_the_popular_list(rec, fake):
    out = rec.recommend([], None, k=4)
    assert list(out) == IDS[:4] and not out.fallback and fake.calls == []


def test_spike_down_falls_back_to_popular_without_the_seen_comics(rec_down):
    out = rec_down.recommend(["c01", "c02"], "r_eval", k=3)
    assert list(out) == ["c03", "c04", "c05"] and out.fallback and out.source == FALLBACK


def test_similar_comics_leave_the_viewed_one_out(rec, rec_down):
    assert "c03" not in rec.similar("c03", k=5) and len(rec.similar("c03", k=5)) == 5
    down = rec_down.similar("c03", k=3)
    assert list(down) == ["c01", "c02", "c04"] and down.fallback


def test_rank_by_taste(rec, rec_down):
    whole = rec.rank(IDS, ["c01"], "r_eval", whole=True)         # recommend's list first, then the rest by popularity
    assert whole[:2] == ["c25", "c24"] and "c01" not in whole and len(whole) == 24
    tag = rec.rank(IDS[:6], ["c01"], "r_eval")                    # score_items: the higher score first
    assert list(tag) == ["c06", "c05", "c04", "c03", "c02"] and tag.source == "SPiKE 추천순"
    down = rec_down.rank(IDS[:6], ["c01"], "r_eval")
    assert list(down) == IDS[1:6] and down.fallback


def test_model_rank_scores_every_comic_left(rec, rec_down):
    out = rec.model_rank("r_eval", exclude=IDS[:6], k=3)
    assert list(out) == ["c25", "c24", "c23"] and out.source == "SPiKE 모델 점수"
    assert list(rec_down.model_rank("r_eval", exclude=[], k=3)) == [] and rec_down.model_rank("r_eval", [], 3).fallback
