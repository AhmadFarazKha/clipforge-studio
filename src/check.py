"""Test every free service from your PC:  python -m src.check"""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import httpx

from .voice import VOICES, _gtts, _speak


def internet() -> str:
    return f"status {httpx.get('https://www.google.com', timeout=15).status_code}"


def script_service() -> str:
    r = httpx.get("https://text.pollinations.ai/Say%20hello", timeout=40, follow_redirects=True)
    r.raise_for_status()
    return f"status {r.status_code}, {len(r.text)} chars"


def image_service() -> str:
    r = httpx.get("https://image.pollinations.ai/prompt/red%20apple",
                  params={"width": 256, "height": 256}, timeout=120, follow_redirects=True)
    r.raise_for_status()
    return f"status {r.status_code}, {r.headers.get('content-type')}"


def edge_voice() -> str:
    out = Path(tempfile.gettempdir()) / "cf_edge.mp3"
    asyncio.run(asyncio.wait_for(_speak("hello", out, VOICES["en"]["Female"]), 30))
    return f"{out.stat().st_size} bytes"


def google_voice() -> str:
    out = Path(tempfile.gettempdir()) / "cf_gtts.mp3"
    _gtts("hello", out, "en")
    return f"{out.stat().st_size} bytes"


TESTS = [
    ("Internet", internet),
    ("Script AI (text.pollinations.ai)", script_service),
    ("Picture AI (image.pollinations.ai)", image_service),
    ("Voice: edge-tts (Microsoft)", edge_voice),
    ("Voice: gTTS (Google)", google_voice),
]

if __name__ == "__main__":
    print("Testing free services (this can take up to a minute)...\n")
    for name, fn in TESTS:
        try:
            print(f"[ OK ]  {name}: {fn()}")
        except Exception as exc:
            print(f"[FAIL]  {name}: {exc!r}"[:220])
