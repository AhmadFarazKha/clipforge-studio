"""ClipForge Studio CLI (the web app is easier: streamlit run app.py).

    python main.py "The history of tea" --lang en
    python main.py "Solar energy" --dry-run
"""
from __future__ import annotations

import argparse

from dotenv import load_dotenv

from src.pipeline import run
from src.voice import VOICES


def main() -> None:
    load_dotenv()
    ap = argparse.ArgumentParser(description="Prompt -> free AI video with voice")
    ap.add_argument("prompt")
    ap.add_argument("--lang", choices=VOICES, default="en")
    ap.add_argument("--gender", choices=["Female", "Male"], default="Female")
    ap.add_argument("--voice", help="override the edge-tts voice name")
    ap.add_argument("--scenes", type=int, default=5)
    ap.add_argument("--sd", action="store_true", help="faster 720p instead of 1080p")
    ap.add_argument("--dry-run", action="store_true", help="plan only, no downloads or rendering")
    a = ap.parse_args()
    report = run(a.prompt, a.lang, a.scenes, a.voice, a.dry_run, gender=a.gender, hd=not a.sd)
    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
