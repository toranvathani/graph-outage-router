from pathlib import Path
import pytest
import engine

CFG = engine.load(Path(__file__).with_name("config.json").read_text())
TASK = "Approve a purchase in Oracle"

def test_fallback_and_dependency():
    s = engine.snapshot(CFG)
    assert engine.graph_route(CFG, TASK, s) == 1
    assert engine.graph_route(CFG, TASK, {**s, "wifi": False}) == 2

def test_nothing_on_means_no_route():
    s = {k: False for k in CFG["services"]}
    assert all(engine.graph_route(CFG, t, s) is None for t in CFG["tasks"])

def test_bad_config_rejected():
    with pytest.raises(ValueError):
        engine.load('{"services":{},"tasks":{}}')

def test_ai_reply_is_restricted_to_known_tasks(monkeypatch):
    import ai
    monkeypatch.setattr(ai, "_ask", lambda key, prompt: TASK)
    assert ai.match_task("k", "q", CFG["tasks"]) == TASK
    monkeypatch.setattr(ai, "_ask", lambda key, prompt: "made up task")
    assert ai.match_task("k", "q", CFG["tasks"]) is None
