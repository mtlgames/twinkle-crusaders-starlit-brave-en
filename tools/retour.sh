#!/bin/sh
# Every tour of the current build and its sheets, from the repo root (Git Bash): sh tools/retour.sh
# About 15 minutes; logs in work/qa/*.log. Then: python -X utf8 tools/qa_review.py, tools/qa_check.py (docs/re/debug.md).
# The original's shots (work/qa/*_jp) must exist already: the same tools with --iso, --states and --out.
export PSP_GRAPHICS=vulkan
Q=work/qa
py() { python -X utf8 "$@"; }
fail() { echo "FAILED: $1 (see $Q/$1.log)"; exit 1; }

py tools/debug/warp.py regen --jobs 4 > $Q/regen.log 2>&1 || fail regen
py tools/tour.py story --jobs 4 > $Q/story.log 2>&1 &
story=$!
py tools/debug/texview.py --redrawn --jobs 3 > $Q/tex.log 2>&1 || { wait $story; fail tex; }
py tools/screens.py run --jobs 4 > $Q/screens.log 2>&1 || { wait $story; fail screens; }
wait $story || fail story

set -e
py tools/tour.py sheets $Q/story_en $Q/tour
py tools/screens.py sheets $Q/tex_en $Q/tour --prefix tex_
py tools/screens.py sheets $Q/screens_en $Q/tour
py tools/screens.py sheets $Q/tex_jp $Q/tour_jp --prefix tex_ --names $Q/tex_en
py tools/screens.py sheets $Q/screens_jp $Q/tour_jp --names $Q/screens_en
