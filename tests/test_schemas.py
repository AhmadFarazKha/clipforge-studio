import pytest
from pydantic import ValidationError

from src.planner import fallback_plan
from src.schemas import RenderReport, SceneSpec, StoryboardPlan


def scene(i=1):
    return SceneSpec(id=i, duration_sec=5, narration="Hi", visual_prompt="sunrise")


def test_default_target_is_30():
    assert StoryboardPlan(title="T", scenes=[scene()]).total_target_sec == 30


def test_duplicate_ids_rejected():
    with pytest.raises(ValidationError):
        StoryboardPlan(title="T", scenes=[scene(1), scene(1)])


def test_bad_duration_rejected():
    with pytest.raises(ValidationError):
        SceneSpec(id=1, duration_sec=0, narration="x", visual_prompt="y")


def test_fallback_plan_is_valid():
    plan = fallback_plan("tea", n=5)
    assert len(plan.scenes) == 5 and round(plan.total_duration_sec) == 30


def test_report_defaults():
    assert RenderReport(dry_run=True, total_duration_sec=1, estimated_cost_usd=0).output_path is None
