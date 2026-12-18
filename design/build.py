"""Build every profile asset.

  python design/build.py            # all components
  python design/build.py hero work  # just these

Each module in design/components/ exposes build() -> {filename: svg_markup};
files are written to ../assets/.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

ASSETS = HERE.parent / "assets"
COMPONENTS = HERE / "components"


def main(names: list[str]) -> None:
    mods = names or sorted(p.stem for p in COMPONENTS.glob("*.py") if not p.stem.startswith("_"))
    ASSETS.mkdir(exist_ok=True)
    for name in mods:
        mod = importlib.import_module(f"components.{name}")
        for filename, svg in mod.build().items():
            out = ASSETS / filename
            out.write_text(svg, encoding="utf-8")
            print(f"{name:>12} -> assets/{filename}  {len(svg.encode()) / 1024:6.1f} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
