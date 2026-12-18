"""Keep the README's pinned-repo block in step with the profile's actual pins.

The pin cards (pin-1.svg ... pin-6.svg) are re-rendered daily on the `output`
branch, but each card's link lives in README.md. This rewrites the block between
the PINS markers from dist/pins.json, and exits 0 either way; it prints
"changed" when the README was rewritten so the workflow knows to commit.

  python design/sync_readme.py --pins dist/pins.json [--readme README.md]
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

START, END = "<!-- PINS:START -->", "<!-- PINS:END -->"
RAW = "https://raw.githubusercontent.com/{repo}/output/pin-{slot}.svg"


def block(pins: list[dict], repo: str) -> str:
    cells = []
    for p in pins:
        alt = f"Pinned repository {p['full_name']}"
        if p.get("description"):
            alt += f": {p['description']}"
        if p.get("language"):
            alt += f" ({p['language']})"
        cells.append(
            f'<a href="{html.escape(p["url"], quote=True)}"><img src="{RAW.format(repo=repo, slot=p["slot"])}" '
            f'width="50%" alt="{html.escape(alt, quote=True)}"></a>'
        )
    # Two per row with no whitespace between the pair, so 50% + 50% fits exactly.
    rows = ["".join(cells[i : i + 2]) for i in range(0, len(cells), 2)]
    return "\n".join([START, *rows, END])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pins", type=Path, required=True)
    ap.add_argument("--readme", type=Path, default=Path(__file__).resolve().parent.parent / "README.md")
    ap.add_argument("--repo", default="Yuvii2109/Yuvii2109", help="owner/name that serves the output branch")
    a = ap.parse_args(argv)

    pins = json.loads(a.pins.read_text(encoding="utf-8"))
    text = a.readme.read_text(encoding="utf-8")
    pat = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pat.search(text):
        print(f"sync_readme: no {START} ... {END} block in {a.readme}", file=sys.stderr)
        return 1
    new = pat.sub(lambda _: block(pins, a.repo), text, count=1)
    if new != text:
        a.readme.write_text(new, encoding="utf-8")
        print("changed")
    else:
        print("unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
