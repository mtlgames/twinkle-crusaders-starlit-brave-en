"""Play the No branch of every 'Skip the battle?' prompt on the current tour build.

    python -X utf8 tools/story_battles.py

Inspect work/play/battles/<section>/ for the load screen, combatants and first turns.
The start is the same cold-boot message state as screens.py. No battle cheats.
"""
import argparse
from pathlib import Path

import screens
import tour
import warp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iso", type=Path, default=warp.ISO)
    parser.add_argument("--states", type=Path, default=Path("work/qa/scenes"))
    parser.add_argument("--out", type=Path, default=Path("work/play/battles"))
    args = parser.parse_args()
    if (args.states / "build.sha1").read_text().strip() != f"{warp.sha1(args.iso)} complete":
        parser.error("regenerate the scene states on this build first")
    prompts = [(name, offset) for name, offset, _, line in tour.messages(args.iso) if line == b"Skip the battle?"]
    if len(prompts) != 12:
        parser.error(f"expected 12 prompts, got {len(prompts)}")
    for name, offset in prompts:
        keys = f"@{offset:x} circle - - . circle . down . circle - . mash:70:26"
        if not screens.play(args, name, "msg", keys):
            raise SystemExit(f"failed route for {name}")


if __name__ == "__main__":
    main()
