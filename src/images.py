"""Free image generation via Pollinations (no key). Falls back to a placeholder."""
from __future__ import annotations

import io
import textwrap
import time
from pathlib import Path
from urllib.parse import quote

import httpx
from PIL import Image, ImageDraw, ImageOps

URL = "https://image.pollinations.ai/prompt/"
SIZE = (1920, 1080)
STYLE = "cinematic still, dramatic lighting, ultra detailed, sharp focus, 35mm film, rich color grading"
MIN_GAP_SEC = 16  # anonymous tier is limited to ~1 request / 15 s
_last_call = 0.0


def _placeholder(prompt: str, path: Path, size: tuple[int, int] = SIZE) -> None:
    img = Image.new("RGB", size, (20, 24, 40))
    draw = ImageDraw.Draw(img)
    draw.multiline_text((120, 400), "\n".join(textwrap.wrap(prompt, 60)), fill=(230, 230, 240), spacing=12)
    img.save(path, "JPEG", quality=95)


def generate_image(prompt: str, path: Path, size: tuple[int, int] = SIZE, retries: int = 3) -> bool:
    """Save a JPEG of `size` to `path`. Returns True if AI-generated, False if placeholder."""
    global _last_call
    for _ in range(retries):
        wait = MIN_GAP_SEC - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
        try:
            r = httpx.get(
                URL + quote(f"{prompt}, {STYLE}"),
                params={"width": size[0], "height": size[1], "model": "flux", "nologo": "true"},
                timeout=180,
                follow_redirects=True,
            )
            if r.status_code == 200:
                img = Image.open(io.BytesIO(r.content)).convert("RGB")
                ImageOps.fit(img, size, Image.LANCZOS).save(path, "JPEG", quality=95)
                return True
        except (httpx.HTTPError, OSError):
            pass
    _placeholder(prompt, path, size)
    return False
