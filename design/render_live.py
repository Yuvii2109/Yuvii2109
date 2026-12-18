"""Render every live asset from one GitHub snapshot.

  GITHUB_TOKEN=... python design/render_live.py --login Yuvii2109 --out-dir dist
  python design/render_live.py --from-json design/.cache/pulse.json --out-dir design/.preview/live [--only arcade]

Writes pulse.svg plus whatever each design/live/<module>.py render(s) returns,
and pins.json (pinned repo names/urls, used to keep the README's links in sync).
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pulse  # noqa: E402

LIVE = sorted(p.stem for p in (HERE / "live").glob("*.py") if not p.stem.startswith("_"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--login")
    ap.add_argument("--from-json", type=Path)
    ap.add_argument("--save-json", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--only", action="append", help=f"render just these modules (choices: {', '.join(LIVE)}, pulse)")
    a = ap.parse_args(argv)

    try:
        if a.from_json:
            snap = json.loads(a.from_json.read_text(encoding="utf-8"))
        else:
            if not a.login:
                ap.error("--login is required unless --from-json is given")
            token = os.environ.get("GITHUB_TOKEN", "").strip()
            if not token:
                raise pulse.PulseError("GITHUB_TOKEN is not set")
            snap = pulse.fetch(a.login, token)
        if a.save_json:
            a.save_json.parent.mkdir(parents=True, exist_ok=True)
            a.save_json.write_text(json.dumps(snap, indent=1) + "\n", encoding="utf-8")
        s = pulse.stats(snap)
    except pulse.PulseError as e:
        print(f"render_live: error: {e}", file=sys.stderr)
        return 1

    a.out_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, str] = {}
    want = set(a.only or LIVE + ["pulse"])
    if "pulse" in want:
        outputs["pulse.svg"] = pulse.render_compact(s)  # the radar (live/arcade.py) owns the calendar
    for name in LIVE:
        if name in want:
            outputs.update(importlib.import_module(f"live.{name}").render(s))
    for fn, svg in outputs.items():
        (a.out_dir / fn).write_text(svg, encoding="utf-8")
        print(f"{fn:>18}  {len(svg.encode()) / 1024:6.1f} KB")
    pins = [{"slot": i + 1, "name": p["name"], "full_name": p["full_name"], "url": p["url"],
             "description": p["description"], "language": p["language"]} for i, p in enumerate(s["pins"])]
    (a.out_dir / "pins.json").write_text(json.dumps(pins, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
