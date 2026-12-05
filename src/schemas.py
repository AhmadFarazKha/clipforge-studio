from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class SceneSpec(BaseModel):
    id: int = Field(ge=1)
    duration_sec: float = Field(gt=0)
    narration: str = Field(min_length=1)
    visual_prompt: str = Field(min_length=1)


class StoryboardPlan(BaseModel):
    title: str = Field(min_length=1)
    total_target_sec: int = Field(default=30, gt=0)
    scenes: list[SceneSpec] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique_scene_ids(self) -> StoryboardPlan:
        ids = [s.id for s in self.scenes]
        if len(ids) != len(set(ids)):
            raise ValueError("scene ids must be unique")
        return self

    @property
    def total_duration_sec(self) -> float:
        return sum(s.duration_sec for s in self.scenes)


class RenderReport(BaseModel):
    dry_run: bool
    total_duration_sec: float = Field(ge=0)
    output_path: str | None = None
    estimated_cost_usd: float = Field(ge=0)
