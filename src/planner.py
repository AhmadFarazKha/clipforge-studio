"""Turn a one-line prompt into a StoryboardPlan (free LLM first, local fallback)."""
from __future__ import annotations

import json
import re
from urllib.parse import quote

import httpx

from .schemas import SceneSpec, StoryboardPlan

TEXT_URL = "https://text.pollinations.ai/"
last_used_fallback = False  # True when the free script AI was unreachable
SCRIPT_CHARS = {"Urdu": r"[\u0600-\u06FF]", "Hindi": r"[\u0900-\u097F]"}

INSTRUCTION = (
    "Write a {total}-second video storyboard about: {topic}. Use exactly {n} scenes. "
    "Narration language: {lang}. Keep each narration to 1-2 short sentences. "
    "Every visual_prompt must be English: one vivid sentence describing a cinematic wide shot "
    "(subject, setting, lighting, camera angle) that clearly shows the topic; no text, no logos, no close-up faces. "
    'Return ONLY JSON: {{"title": str, "scenes": [{{"id": 1, "duration_sec": number, '
    '"narration": str, "visual_prompt": str}}]}}'
)


def fallback_plan(topic: str, n: int = 5, total: int = 30) -> StoryboardPlan:
    """Works offline (English only) so the pipeline never blocks."""
    beats = [
        "Meet {t}.",
        "Here is why {t} matters.",
        "Look closely at the key details of {t}.",
        "Imagine the possibilities with {t}.",
        "That is {t}. Thanks for watching!",
    ]
    scenes = [
        SceneSpec(
            id=i + 1,
            duration_sec=total / n,
            narration=beats[i % len(beats)].format(t=topic),
            visual_prompt=f"cinematic wide shot, {topic}, scene {i + 1}",
        )
        for i in range(n)
    ]
    return StoryboardPlan(title=topic[:60], total_target_sec=total, scenes=scenes)


def make_plan(topic: str, n: int = 5, lang: str = "English", total: int = 30,
              strict: bool = False) -> StoryboardPlan:
    """strict=True raises instead of using the English fallback (for Urdu/Hindi)."""
    global last_used_fallback
    last_used_fallback = False
    prompt = INSTRUCTION.format(total=total, topic=topic, n=n, lang=lang)
    last: Exception | None = None
    for _ in range(3):
        try:
            r = httpx.get(TEXT_URL + quote(prompt), timeout=60, follow_redirects=True)
            r.raise_for_status()
            text = r.text
            data = json.loads(text[text.index("{") : text.rindex("}") + 1])
            data["total_target_sec"] = total
            plan = StoryboardPlan.model_validate(data)
            pattern = SCRIPT_CHARS.get(lang)
            if pattern and not all(re.search(pattern, s.narration) for s in plan.scenes):
                raise ValueError(f"narration is not in {lang}")
            return plan
        except Exception as exc:  # network, parsing, or validation problems
            last = exc
    if strict:
        raise RuntimeError(f"Script service is busy ({type(last).__name__}). Please try again in a minute.")
    last_used_fallback = True
    print(f"[planner] free LLM unavailable ({type(last).__name__}); using fallback plan")
    return fallback_plan(topic, n, total)
