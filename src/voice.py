"""Free text-to-speech with two engines and automatic backup. Returns audio length in seconds.

Check which engine works on your PC:  python -m src.voice
"""
from __future__ import annotations

import asyncio
import time
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

VOICES = {
    "en": {"Female": "en-US-AriaNeural", "Male": "en-US-GuyNeural"},
    "ur": {"Female": "ur-PK-UzmaNeural", "Male": "ur-PK-AsadNeural"},
    "hi": {"Female": "hi-IN-SwaraNeural", "Male": "hi-IN-MadhurNeural"},
}


async def _speak(text: str, path: Path, voice: str) -> None:
    await edge_tts.Communicate(text, voice).save(str(path))


def _gtts(text: str, path: Path, voice: str) -> None:
    from gtts import gTTS

    gTTS(text, lang=voice.split("-")[0]).save(str(path))  # "ur-PK-..." -> "ur"


def synthesize(text: str, path: Path, voice: str, engine: str = "auto",
               retries: int = 2, timeout: int = 30) -> float:
    """engine: 'auto' = edge-tts first (best voices), 'google' = Google first (most reliable)."""
    errors: list[str] = []

    def edge() -> None:
        for i in range(retries):
            try:
                asyncio.run(asyncio.wait_for(_speak(text, path, voice), timeout))
                return
            except Exception as exc:
                errors.append(f"edge-tts: {exc!r}"[:90])
                if i < retries - 1:
                    time.sleep(2)
        raise RuntimeError("edge-tts failed")

    def google() -> None:
        try:
            _gtts(text, path, voice)
        except Exception as exc:
            errors.append(f"gTTS: {exc!r}"[:90])
            raise

    for attempt in ((google, edge) if engine == "google" else (edge, google)):
        try:
            attempt()
            return float(MP3(str(path)).info.length)
        except Exception:
            continue
    raise RuntimeError("Voice failed: " + " | ".join(errors) + ". Run `python -m src.voice` to diagnose.")


if __name__ == "__main__":  # quick diagnosis
    import tempfile

    out = Path(tempfile.gettempdir()) / "clipforge_voice_test.mp3"
    tests = {
        "edge-tts": lambda: asyncio.run(asyncio.wait_for(_speak("چائے", out, VOICES["ur"]["Female"]), 30)),
        "gTTS": lambda: _gtts("چائے", out, "ur"),
    }
    for name, fn in tests.items():
        try:
            fn()
            print(f"{name}: OK ({float(MP3(str(out)).info.length):.1f}s of audio)")
        except Exception as exc:
            print(f"{name}: FAILED -> {exc!r}")
