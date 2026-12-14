"""spike.py: the MCP and A2A clients against the fake SPiKE (conftest.py)."""
import pytest

import spike
from conftest import BASE, CLOSED


def mcp(url=BASE + "/mcp"):
    return spike.McpClient(url, "spk_comics_test", timeout=5)


def test_a_tool_call_returns_its_structured_content(fake):
    out = mcp().call("recommend", {"domain": "comics", "user_id": "r_eval", "n": 3})
    assert [x["item_id"] for x in out["items"]] == ["c25", "c24", "c23"]
    assert fake.calls == [("recommend", {"domain": "comics", "user_id": "r_eval", "n": 3})]


def test_a_tool_refusal_is_a_tool_error():
    with pytest.raises(spike.SpikeToolError, match="학습 데이터에 없는 사용자"):
        mcp().call("recommend", {"domain": "comics", "user_id": "r_new"})


def test_a_restarted_server_gets_a_new_session(fake):
    client = mcp()
    client.call("recommend", {"domain": "comics", "user_items": ["c01"], "n": 1})
    fake.session = "s2"                                    # the server forgot the old session (404)
    out = client.call("recommend", {"domain": "comics", "user_items": ["c01"], "n": 1})
    assert out["items"] and client.session == "s2"


@pytest.mark.parametrize("mode", ["down", "html"])
def test_a_server_that_fails_or_answers_no_json_is_down(fake, mode):
    fake.mode = mode
    with pytest.raises(spike.SpikeDown):
        mcp().call("recommend", {"domain": "comics", "user_id": "r_eval"})
    with pytest.raises(spike.SpikeDown):
        spike.AgentClient(BASE + "/", "k", timeout=5).send("추천")


def test_nothing_listening_is_down():
    with pytest.raises(spike.SpikeDown):
        mcp(CLOSED + "/mcp").call("recommend", {"domain": "comics"})
    with pytest.raises(spike.SpikeDown):
        spike.AgentClient(CLOSED, "k", timeout=5).send("추천")


def test_the_agent_answer_is_read_from_the_task(fake):
    r = spike.AgentClient(BASE, "spk_comics_test", timeout=5).send("추천", {"n": 2, "user_id": "r_eval"})
    assert (r.state, r.text, r.context_id, r.task_id) == ("completed", "골랐어요.", "ctx1", "t1")
    assert [x["item_id"] for x in r.data["items"]] == ["c24", "c25"] and r.data["reason_summary"]
    sent = fake.calls[-1][1]
    assert sent["role"] == "ROLE_USER" and sent["parts"] == [{"text": "추천"}, {"data": {"n": 2, "user_id": "r_eval"}}]


def test_whole_floats_from_a2a_become_ints():
    assert spike._ints({"n": 2.0, "x": [1.0, 1.5], "s": "a"}) == {"n": 2, "x": [1, 1.5], "s": "a"}
