"""Shared pipeline used by the CLI (main.py) and the web app (app.py)."""
from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from .images import generate_image
from .planner import make_plan
from .render import concat, make_clip
from .schemas import RenderReport, StoryboardPlan
from .voice import VOICES, synthesize

LANG_NAMES = {"en": "English", "ur": "Urdu", "hi": "Hindi"}


def make_storyboard(prompt: str, lang: str = "en", scenes: int = 5) -> StoryboardPlan:
    return make_plan(prompt, scenes, LANG_NAMES[lang], strict=lang != "en")


def render_video(plan: StoryboardPlan, lang: str = "en", gender: str = "Female",
                 voice: str | None = None, hd: bool = True,
                 log: Callable[[str], None] = print,
                 progress: Callable[[float], None] = lambda p: None,
                 engine: str = "auto") -> RenderReport:
    size = (1920, 1080) if hd else (1280, 720)
    slug = re.sub(r"[^a-z0-9]+", "-", plan.title.lower()).strip("-")[:30] or "video"
    work = Path("outputs") / f"{slug}-{datetime.now():%H%M%S}"
    work.mkdir(parents=True, exist_ok=True)
    voice = voice or VOICES[lang][gender]

    n = len(plan.scenes)
    clips: list[Path] = []
    total = 0.0
    for i, s in enumerate(plan.scenes):
        img, aud, clip = work / f"{s.id}.jpg", work / f"{s.id}.mp3", work / f"{s.id}.mp4"
        log(f"Scene {s.id}/{n}: voice...")
        length = synthesize(s.narration, aud, voice, engine)  # first, so a voice problem fails fast
        log(f"Scene {s.id}/{n}: picture + animation...")
        if not generate_image(s.visual_prompt, img, size):
            log("  (image service unavailable, used placeholder)")
        make_clip(img, aud, clip, length, motion=i, size=size)
        clips.append(clip)
        total += length
        progress((i + 1) / (n + 1))

    final = work / "final.mp4"
    log("Joining scenes...")
    concat(clips, final)
    progress(1.0)
    return RenderReport(dry_run=False, total_duration_sec=round(total, 2),
                        output_path=str(final), estimated_cost_usd=0.0)


def run(prompt: str, lang: str = "en", scenes: int = 5, voice: str | None = None,
        dry_run: bool = False, log: Callable[[str], None] = print,
        gender: str = "Female", hd: bool = True) -> RenderReport:
    plan = make_storyboard(prompt, lang, scenes)
    log(f"Plan: {plan.title} ({len(plan.scenes)} scenes)")
    if dry_run:
        return RenderReport(dry_run=True, total_duration_sec=plan.total_duration_sec,
                            output_path=None, estimated_cost_usd=0.0)
    return render_video(plan, lang, gender, voice, hd, log)
