"""Render assets the way GitHub shows them: inside <img>, on GitHub's dark and
light canvases, via headless Chrome. <img> mode is what matters - it blocks
external fonts/scripts exactly like github.com does.

  python design/preview.py assets/hero.svg              # -> design/.preview/hero.png
  python design/preview.py assets/a.svg assets/b.svg --pair   # side by side at 50%
  python design/preview.py assets/hero.svg --time 4000 --width 880
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / ".preview"
CHROME = os.environ.get(
    "YS_CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
THEMES = {"dark": "#0d1117", "light": "#ffffff"}


def viewbox(svg: Path) -> tuple[float, float]:
    head = svg.read_text(encoding="utf-8")[:2000]
    m = re.search(r'viewBox="([\d.\-\s]+)"', head)
    _, _, w, h = (float(v) for v in m.group(1).split())
    return w, h


def shoot(html: str, out: Path, w: int, h: int, time_ms: int) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html, encoding="utf-8")
        cmd = [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            "--allow-file-access-from-files",
            f"--user-data-dir={tmp}/profile",
            f"--window-size={w},{h}",
            "--force-device-scale-factor=1",
            f"--virtual-time-budget={time_ms}",
            f"--screenshot={out}",
            page.as_uri(),
        ]
        subprocess.run(cmd, check=True, timeout=120, capture_output=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("svgs", nargs="+", type=Path)
    ap.add_argument("--width", type=int, default=880, help="README column width to simulate")
    ap.add_argument("--time", type=int, default=2500, help="ms of animation to advance")
    ap.add_argument("--pair", action="store_true", help="lay the given SVGs out 2 per row at 50%%")
    ap.add_argument("--theme", choices=["dark", "light", "both"], default="both")
    ap.add_argument("--out", type=Path, help="output png (default design/.preview/<name>.png)")
    a = ap.parse_args()

    svgs = [p.resolve() for p in a.svgs]
    col = a.width
    pad = 24
    themes = list(THEMES) if a.theme == "both" else [a.theme]

    if a.pair:
        rows, height = [], 0
        for i in range(0, len(svgs), 2):
            pair = svgs[i : i + 2]
            imgs = "".join(f'<img src="{p.as_uri()}" width="50%">' for p in pair)
            rows.append(f"<p>{imgs}</p>")
            vw, vh = viewbox(pair[0])
            height += col / 2 * vh / vw + 16
        body = "".join(rows)
    else:
        body = "".join(f'<p><img src="{p.as_uri()}" width="100%"></p>' for p in svgs)
        height = sum(col * vh / vw + 16 for vw, vh in map(viewbox, svgs))

    sections = "".join(
        f'<section style="background:{bg};padding:{pad}px;width:{col}px">{body}</section>' for bg in
        (THEMES[t] for t in themes)
    )
    html = (
        "<!doctype html><meta charset=utf-8><style>"
        "html,body{margin:0;background:#1f2328}p{margin:0 0 16px;line-height:0}"
        "img{max-width:100%;vertical-align:top}"
        "</style>" + sections
    )
    total_h = int((height + pad * 2) * len(themes)) + 4
    name = a.out or OUT / (svgs[0].stem + ("-pair" if a.pair else "") + ".png")
    shoot(html, Path(name), col + pad * 2, total_h, a.time)
    print(name)


if __name__ == "__main__":
    if not Path(CHROME).exists() and not shutil.which(CHROME):
        raise SystemExit(f"Chrome not found at {CHROME}; set YS_CHROME")
    main()
