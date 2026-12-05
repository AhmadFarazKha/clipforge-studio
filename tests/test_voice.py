import subprocess

import imageio_ffmpeg
import pytest

from src import voice


@pytest.fixture
def mp3(tmp_path):
    p = tmp_path / "src.mp3"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", "sine=frequency=300:duration=1", "-q:a", "9", str(p)], check=True)
    return p


def fake_ok(src):
    return lambda text, path, v: path.write_bytes(src.read_bytes())


async def failing(*a, **k):
    raise ConnectionError("closed")


def test_falls_back_to_google_when_edge_fails(monkeypatch, mp3, tmp_path):
    monkeypatch.setattr(voice, "_speak", failing)
    monkeypatch.setattr(voice, "_gtts", fake_ok(mp3))
    monkeypatch.setattr(voice.time, "sleep", lambda s: None)
    assert voice.synthesize("hi", tmp_path / "o.mp3", "ur-PK-UzmaNeural") > 0.5


def test_google_engine_goes_first(monkeypatch, mp3, tmp_path):
    monkeypatch.setattr(voice, "_speak", failing)  # would fail if tried
    monkeypatch.setattr(voice, "_gtts", fake_ok(mp3))
    assert voice.synthesize("hi", tmp_path / "o.mp3", "en-US-AriaNeural", engine="google") > 0.5


def test_both_fail_gives_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "_speak", failing)
    monkeypatch.setattr(voice, "_gtts", lambda *a: (_ for _ in ()).throw(ModuleNotFoundError("gtts")))
    monkeypatch.setattr(voice.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="python -m src.voice"):
        voice.synthesize("hi", tmp_path / "o.mp3", "ur-PK-UzmaNeural")
