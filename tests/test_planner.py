import json

import pytest

from src import planner

SCENES = [{"id": i, "duration_sec": 6, "narration": text, "visual_prompt": "a shot"}
          for i, text in enumerate(["Hello there", "More text"], start=1)]


class FakeResp:
    def __init__(self, text): self.text = text
    def raise_for_status(self): pass


def test_urdu_request_rejects_english_script(monkeypatch):
    monkeypatch.setattr(planner.httpx, "get", lambda *a, **k: FakeResp(json.dumps({"title": "T", "scenes": SCENES})))
    with pytest.raises(RuntimeError):
        planner.make_plan("tea", 2, "Urdu", strict=True)


def test_urdu_script_accepted(monkeypatch):
    urdu = [dict(s, narration="چائے ایک مشروب ہے") for s in SCENES]
    monkeypatch.setattr(planner.httpx, "get", lambda *a, **k: FakeResp(json.dumps({"title": "T", "scenes": urdu})))
    assert len(planner.make_plan("tea", 2, "Urdu", strict=True).scenes) == 2