"""Font pipeline for the profile SVGs.

GitHub renders README images through <img>, which blocks every external
resource. The only way to get the portfolio's real typefaces into an SVG is to
embed them. This module downloads the three open-source (SIL OFL) families the
portfolio uses, pins each variable font to a static instance, measures text
with HarfBuzz (falls back to advance widths), and emits per-SVG WOFF2 subsets
containing only the glyphs that SVG actually uses.
"""

from __future__ import annotations

import base64
import hashlib
import io
import os
import urllib.request
from functools import lru_cache
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

try:  # precise shaping (kerning, ligatures) when available
    import uharfbuzz as hb
except Exception:  # pragma: no cover - fallback path
    hb = None

ROOT = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("YS_FONT_CACHE", ROOT / ".cache" / "fonts"))

SOURCES = {
    "mona": (
        "https://raw.githubusercontent.com/github/mona-sans/main/fonts/variable/"
        "MonaSansVF%5Bopsz%2Cwght%5D.ttf"
    ),
    "fraunces-italic": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/fraunces/"
        "Fraunces-Italic%5BSOFT%2CWONK%2Copsz%2Cwght%5D.ttf"
    ),
    "atkmono": (
        "https://raw.githubusercontent.com/google/fonts/main/ofl/atkinsonhyperlegiblemono/"
        "AtkinsonHyperlegibleMono%5Bwght%5D.ttf"
    ),
}

# face key -> (source, axis pins, CSS fallback stack)
SANS_FALLBACK = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
SERIF_FALLBACK = "Georgia, 'Times New Roman', serif"
MONO_FALLBACK = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FACES: dict[str, tuple[str, dict[str, float], str]] = {
    "sans-400": ("mona", {"wght": 400, "opsz": 0}, SANS_FALLBACK),
    "sans-500": ("mona", {"wght": 500, "opsz": 0}, SANS_FALLBACK),
    "sans-650": ("mona", {"wght": 650, "opsz": 0}, SANS_FALLBACK),
    "sans-800": ("mona", {"wght": 800, "opsz": 0}, SANS_FALLBACK),
    # Display cut: same family pinned at the top of the optical-size axis.
    "display-650": ("mona", {"wght": 650, "opsz": 100}, SANS_FALLBACK),
    "display-800": ("mona", {"wght": 800, "opsz": 100}, SANS_FALLBACK),
    "serif-italic": (
        "fraunces-italic",
        {"wght": 400, "opsz": 72, "SOFT": 0, "WONK": 1},
        SERIF_FALLBACK,
    ),
    "serif-italic-600": (
        "fraunces-italic",
        {"wght": 600, "opsz": 72, "SOFT": 0, "WONK": 1},
        SERIF_FALLBACK,
    ),
    "mono-400": ("atkmono", {"wght": 400}, MONO_FALLBACK),
    "mono-700": ("atkmono", {"wght": 700}, MONO_FALLBACK),
}


def _download(key: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{key}.ttf"
    if not path.exists():
        req = urllib.request.Request(SOURCES[key], headers={"User-Agent": "profile-svg-build"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
    return path


@lru_cache(maxsize=None)
def static_path(face: str) -> Path:
    """Return a static TTF for a face, instancing the variable source once."""
    source, pins, _ = FACES[face]
    out = CACHE / "static" / f"{face}.ttf"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = TTFont(_download(source))
    inst = instantiateVariableFont(vf, pins, updateFontNames=False)
    tmp = out.with_suffix(".part")
    inst.save(tmp)
    tmp.replace(out)
    return out


@lru_cache(maxsize=None)
def _tt(face: str) -> TTFont:
    return TTFont(static_path(face), lazy=True)


@lru_cache(maxsize=None)
def _hb_font(face: str):
    blob = hb.Blob.from_file_path(str(static_path(face)))
    font = hb.Font(hb.Face(blob))
    return font


def upem(face: str) -> int:
    return _tt(face)["head"].unitsPerEm


@lru_cache(maxsize=4096)
def _advance_units(face: str, text: str) -> int:
    if hb is not None:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        # Mona Sans maps a -> a.ss05 via 'rlig' at low optical sizes. The embedded
        # subsets don't keep 'rlig', so browsers draw the default glyphs; measure
        # those too (verified against Chrome's getBBox to within 0.1px).
        hb.shape(_hb_font(face), buf, {"kern": True, "liga": True, "rlig": False})
        return sum(p.x_advance for p in buf.glyph_positions)
    font = _tt(face)
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            g = cmap.get(ord("?"), ".notdef")
        total += hmtx[g][0]
    return total


def measure(text: str, face: str, size: float, letter_spacing: float = 0.0) -> float:
    """Rendered width in px. letter_spacing is in px and applied per character,
    matching how Chrome/Firefox apply SVG letter-spacing (trailing one excluded)."""
    if not text:
        return 0.0
    w = _advance_units(face, text) / upem(face) * size
    return w + letter_spacing * max(0, len(text) - 1)


def metrics(face: str, size: float) -> tuple[float, float, float]:
    """(ascender, descender(positive), cap height) in px for vertical centring."""
    f = _tt(face)
    u = upem(face)
    os2 = f["OS/2"]
    cap = getattr(os2, "sCapHeight", 0) or int(u * 0.7)
    return (os2.sTypoAscender / u * size, -os2.sTypoDescender / u * size, cap / u * size)


_SUBSET_CACHE: dict[str, str] = {}


def woff2_data_uri(face: str, chars: str) -> str:
    """Subset a face to `chars` and return a base64 WOFF2 data URI."""
    chars = "".join(sorted(set(chars) | {" "}))
    key = hashlib.sha1(f"{face}|{chars}".encode()).hexdigest()
    if key in _SUBSET_CACHE:
        return _SUBSET_CACHE[key]
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "tnum", "lnum"]
    opts.hinting = False
    opts.desubroutinize = True
    opts.notdef_outline = True
    opts.name_IDs = [0, 1, 2, 3, 4, 5, 6]  # keep copyright/licence-identifying names
    opts.name_languages = [0x409]
    opts.drop_tables += ["DSIG", "STAT"]
    # Pin head.modified so rebuilds are byte-identical (no git churn), on any machine.
    font = TTFont(static_path(face), recalcTimestamp=False)
    font["head"].modified = font["head"].created
    sub = subset.Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    uri = "data:font/woff2;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    _SUBSET_CACHE[key] = uri
    return uri


def family_name(face: str) -> str:
    return f"ys-{face}"


def font_stack(face: str) -> str:
    return f"'{family_name(face)}', {FACES[face][2]}"
