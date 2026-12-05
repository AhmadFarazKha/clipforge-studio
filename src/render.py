"""Assemble image + audio clips into one 1080p MP4 using the bundled ffmpeg."""
from __future__ import annotations

import subprocess
from pathlib import Path

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30
TAIL = 0.5   # seconds of silence after the narration
FADE = 0.4   # seconds of fade in/out between scenes


def _run(args: list[str]) -> None:
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", *args], check=True)


def _motion(kind: int, n: int) -> str:
    """Camera move for one scene (centered, smooth). `on` = output frame number."""
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    moves = [
        f"z='1+0.25*on/{n}':x='{cx}':y='{cy}'",                      # slow zoom in
        f"z='1.25-0.25*on/{n}':x='{cx}':y='{cy}'",                   # slow zoom out
        f"z='1.2':x='(iw-iw/zoom)*on/{n}':y='{cy}'",                 # pan left -> right
        f"z='1.2':x='(iw-iw/zoom)*(1-on/{n})':y='{cy}'",             # pan right -> left
    ]
    return moves[kind % len(moves)]


def make_clip(image: Path, audio: Path, out: Path, duration: float, motion: int = 0,
              size: tuple[int, int] = (1920, 1080)) -> None:
    """One scene: cinematic camera move + fades, with the narration on top."""
    total = duration + TAIL
    n = int(total * FPS) + 1
    w, h = size
    bw, bh = round(w * 5 / 3 / 2) * 2, round(h * 5 / 3 / 2) * 2  # oversample for smooth motion
    vf = (
        f"scale={bw}:{bh},zoompan={_motion(motion, n)}:d={n}:s={w}x{h}:fps={FPS},"
        f"fade=t=in:d={FADE},fade=t=out:st={total - FADE:.2f}:d={FADE},format=yuv420p"
    )
    af = f"afade=t=in:d=0.15,apad=pad_dur={TAIL},afade=t=out:st={total - 0.3:.2f}:d=0.3"
    _run([
        "-i", str(image), "-i", str(audio), "-vf", vf, "-af", af, "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(out),
    ])


def concat(clips: list[Path], out: Path) -> None:
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file '{c.resolve().as_posix()}'\n" for c in clips), encoding="utf-8")
    _run(["-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(out)])
    listing.unlink()
