"""Design kit: portfolio tokens + SVG primitives.

Every asset in ../assets is produced with this module so the GitHub profile
reads as one system with https://yuvraj-sachdeva.is-a.dev/ :
near-black surfaces, hairline borders, ember accents, mono uppercase labels,
Mona Sans headings and the Fraunces italic accent.
"""

from __future__ import annotations

import html
from collections import defaultdict

import fonts

# ---------------------------------------------------------------------------
# Tokens (lifted from the portfolio's :root custom properties)
# ---------------------------------------------------------------------------
BG_0 = "#07080b"
BG_1 = "#0f1014"
BG_2 = "#17191e"
BG_3 = "#202329"
LINE_1 = "#292b30"
LINE_2 = "#71747c"
TEXT_1 = "#eff0f3"
TEXT_2 = "#babec4"
TEXT_3 = "#9598a0"
TEXT_4 = "#60636a"
HEADING = "#c3c6cd"  # oklch(0.8 0.01 258) - the silver used for h1/h2
EMBER = "#fda856"
EMBER_HI = "#fdca8a"
EMBER_DEEP = "#ef6c22"
ON_EMBER = "#180f09"
SIGNAL = "#55e1f0"
SIGNAL_DEEP = "#18b1cd"
OK = "#74e29f"
SIM = "#c6b1f0"
DANGER = "#f97770"
BRAND = "#ca9a5d"

R_CHIP = 4
R_CONTROL = 8
R_CARD = 14
R_MEDIA = 20

EASE_OUT = "cubic-bezier(.16, 1, .3, 1)"
EASE_IN_OUT = "cubic-bezier(.65, 0, .35, 1)"

# Canvas widths. GitHub's profile README column is ~830-880px wide, so full
# bleed assets are authored at 900 units and scale ~1:1 on desktop. Half-width
# cards are 450 units and are placed two per row with width="50%".
FULL_W = 900
HALF_W = 450
GUTTER = 5  # transparent inset on every asset edge -> 10 unit gap between halves

MONO_TRACK = 0.16  # em letter-spacing of the mono uppercase labels


def n(v: float) -> str:
    """Compact number formatting for SVG attributes."""
    if isinstance(v, int):
        return str(v)
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------------------------------------------------------------------------
# Document builder
# ---------------------------------------------------------------------------
class Doc:
    """Accumulates SVG markup and the glyphs each embedded face must carry."""

    def __init__(self, width: float, height: float, title: str, desc: str = ""):
        self.w = width
        self.h = height
        self.title = title
        self.desc = desc
        self._defs: list[str] = []
        self._css: list[str] = []
        self._body: list[str] = []
        self._chars: dict[str, set[str]] = defaultdict(set)
        self._ids: dict[str, int] = defaultdict(int)

    # -- registration -------------------------------------------------------
    def uid(self, name: str) -> str:
        self._ids[name] += 1
        k = self._ids[name]
        return name if k == 1 else f"{name}{k}"

    def font(self, face: str, text: str) -> str:
        """Register glyphs for `face` and return the CSS font-family stack."""
        if face not in fonts.FACES:
            raise KeyError(f"unknown face {face!r}; choose from {sorted(fonts.FACES)}")
        self._chars[face].update(text)
        return fonts.font_stack(face)

    def add(self, *chunks: str) -> None:
        self._body.extend(c for c in chunks if c)

    def defs(self, *chunks: str) -> None:
        self._defs.extend(c for c in chunks if c)

    def css(self, *rules: str) -> None:
        self._css.extend(rules)

    # -- text -----------------------------------------------------------------
    def text(
        self,
        x: float,
        y: float,
        content: str,
        *,
        face: str = "sans-400",
        size: float = 16,
        fill: str = TEXT_2,
        ls: float = 0.0,
        anchor: str = "start",
        opacity: float | None = None,
        cls: str | None = None,
        attrs: str = "",
    ) -> str:
        """A single-run <text>. `ls` is letter-spacing in px."""
        fam = self.font(face, content)
        a = [
            f'x="{n(x)}"',
            f'y="{n(y)}"',
            f'font-family="{esc(fam)}"',
            f'font-size="{n(size)}"',
            f'fill="{fill}"',
        ]
        if ls:
            a.append(f'letter-spacing="{n(ls)}"')
        if anchor != "start":
            a.append(f'text-anchor="{anchor}"')
        if opacity is not None:
            a.append(f'opacity="{n(opacity)}"')
        if cls:
            a.append(f'class="{cls}"')
        if attrs:
            a.append(attrs)
        return f"<text {' '.join(a)}>{esc(content)}</text>"

    def runs(
        self,
        x: float,
        y: float,
        parts: list[dict],
        *,
        anchor: str = "start",
        cls: str | None = None,
        attrs: str = "",
    ) -> str:
        """Mixed-face line. parts: [{text, face, size, fill, ls?, cls?, attrs?}].
        The browser lays the tspans out, so anchor=middle centres the whole line."""
        spans = []
        for p in parts:
            fam = self.font(p["face"], p["text"])
            a = [
                f'font-family="{esc(fam)}"',
                f'font-size="{n(p.get("size", 16))}"',
                f'fill="{p.get("fill", TEXT_2)}"',
            ]
            if p.get("ls"):
                a.append(f'letter-spacing="{n(p["ls"])}"')
            if p.get("cls"):
                a.append(f'class="{p["cls"]}"')
            if p.get("attrs"):
                a.append(p["attrs"])
            spans.append(f"<tspan {' '.join(a)}>{esc(p['text'])}</tspan>")
        a = [f'x="{n(x)}"', f'y="{n(y)}"']
        if anchor != "start":
            a.append(f'text-anchor="{anchor}"')
        if cls:
            a.append(f'class="{cls}"')
        if attrs:
            a.append(attrs)
        return f"<text {' '.join(a)} xml:space=\"preserve\">{''.join(spans)}</text>"

    # -- output ---------------------------------------------------------------
    def render(self) -> str:
        faces = []
        for face in sorted(self._chars):
            uri = fonts.woff2_data_uri(face, "".join(self._chars[face]))
            faces.append(
                f"@font-face{{font-family:'{fonts.family_name(face)}';"
                f"src:url({uri}) format('woff2');font-display:block}}"
            )
        css = "\n".join(
            faces
            + self._css
            + [
                "@media (prefers-reduced-motion: reduce){*,*::before,*::after"
                "{animation:none!important;transition:none!important}}"
            ]
        )
        title_id = "t"
        desc_id = "d"
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(self.w)}" height="{n(self.h)}" '
            f'viewBox="0 0 {n(self.w)} {n(self.h)}" fill="none" role="img" '
            f'aria-labelledby="{title_id} {desc_id}">'
        )
        parts = [
            head,
            f'<title id="{title_id}">{esc(self.title)}</title>',
            f'<desc id="{desc_id}">{esc(self.desc)}</desc>',
            f"<style>{css}</style>",
        ]
        if self._defs:
            parts.append("<defs>" + "".join(self._defs) + "</defs>")
        parts.extend(self._body)
        parts.append("</svg>")
        return "\n".join(parts) + "\n"


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------
def width(text: str, face: str, size: float, ls: float = 0.0) -> float:
    return fonts.measure(text, face, size, ls)


def track(size: float, em: float = MONO_TRACK) -> float:
    """Letter-spacing in px for an em value."""
    return size * em


def wrap(text: str, face: str, size: float, max_w: float, ls: float = 0.0) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if cur and fonts.measure(trial, face, size, ls) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def paragraph(
    doc: Doc,
    x: float,
    y: float,
    text: str,
    *,
    max_w: float,
    face: str = "sans-400",
    size: float = 15,
    line_h: float | None = None,
    fill: str = TEXT_2,
    anchor: str = "start",
    ls: float = 0.0,
    cls: str | None = None,
) -> tuple[str, float]:
    """Wrapped text block. Returns (svg, total height). `y` is first baseline."""
    lh = line_h or size * 1.5
    lines = wrap(text, face, size, max_w, ls)
    out = [
        doc.text(x, y + i * lh, line, face=face, size=size, fill=fill, anchor=anchor, ls=ls, cls=cls)
        for i, line in enumerate(lines)
    ]
    return "".join(out), lh * len(lines)


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------
def mono_label(
    doc: Doc,
    x: float,
    y: float,
    text: str,
    *,
    size: float = 11,
    fill: str = TEXT_3,
    em: float = MONO_TRACK,
    anchor: str = "start",
    face: str = "mono-400",
    cls: str | None = None,
    opacity: float | None = None,
) -> str:
    """Portfolio-style eyebrow: mono, uppercase, widely tracked."""
    return doc.text(
        x, y, text.upper(), face=face, size=size, fill=fill, ls=track(size, em),
        anchor=anchor, cls=cls, opacity=opacity,
    )


CHIP_VARIANTS = {
    # name: (stroke, stroke-opacity, fill, fill-opacity, text)
    "outline": (LINE_2, 0.9, BG_0, 0.0, TEXT_2),
    "quiet": (LINE_1, 1.0, BG_2, 0.6, TEXT_3),
    "ok": (OK, 0.75, OK, 0.06, OK),
    "ember": (EMBER, 0.6, EMBER, 0.08, EMBER),
    "signal": (SIGNAL, 0.55, SIGNAL, 0.06, SIGNAL),
    "sim": (SIM, 0.55, SIM, 0.06, SIM),
    "solid": (EMBER, 1.0, EMBER, 1.0, ON_EMBER),
}


def chip_width(label: str, *, size: float = 10.5, pad: float = 9, em: float = 0.12) -> float:
    return width(label.upper(), "mono-400", size, track(size, em)) + pad * 2


def chip(
    doc: Doc,
    x: float,
    y: float,
    label: str,
    *,
    variant: str = "outline",
    size: float = 10.5,
    h: float = 22,
    pad: float = 9,
    em: float = 0.12,
    face: str = "mono-400",
    cls: str | None = None,
) -> tuple[str, float]:
    """Outlined tag like the portfolio's COUNT / MEASURED / FULL-TIME chips.
    (x, y) is the top-left corner. Returns (svg, width)."""
    stroke, so, fill, fo, tc = CHIP_VARIANTS[variant]
    label = label.upper()
    ls = track(size, em)
    tw = width(label, face, size, ls)
    w = tw + pad * 2
    _, _, cap = fonts.metrics(face, size)
    ty = y + h / 2 + cap / 2
    c = f' class="{cls}"' if cls else ""
    svg = (
        f"<g{c}>"
        f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" rx="{R_CHIP}" '
        f'fill="{fill}" fill-opacity="{n(fo)}" stroke="{stroke}" stroke-opacity="{n(so)}"/>'
        + doc.text(x + pad, ty, label, face=face, size=size, fill=tc, ls=ls)
        + "</g>"
    )
    return svg, w


def chip_row(
    doc: Doc, x: float, y: float, labels: list[tuple[str, str]] | list[str], *, gap: float = 8, **kw
) -> tuple[str, float]:
    """Lay chips out left to right. labels: ["A", ...] or [(label, variant), ...]."""
    out, cx = [], x
    for item in labels:
        label, variant = (item, kw.get("variant", "outline")) if isinstance(item, str) else item
        opts = {k: v for k, v in kw.items() if k != "variant"}
        svg, w = chip(doc, cx, y, label, variant=variant, **opts)
        out.append(svg)
        cx += w + gap
    return "".join(out), cx - gap - x


def card(
    doc: Doc,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    r: float = R_CARD,
    fill: str = BG_1,
    stroke: str = LINE_1,
    highlight: bool = True,
    cls: str | None = None,
) -> str:
    """Portfolio card: bg-1 surface, hairline border, 6% top edge light."""
    c = f' class="{cls}"' if cls else ""
    out = [
        f'<rect{c} x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" rx="{n(r)}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    ]
    if highlight:
        gid = doc.uid("edge")
        # userSpaceOnUse: an objectBoundingBox gradient is ignored on the
        # zero-height path below, which made the edge light never render.
        doc.defs(
            f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
            f'x1="{n(x + r)}" y1="0" x2="{n(x + w - r)}" y2="0">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".14"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        )
        out.append(
            f'<path d="M{n(x + r)} {n(y + 1)}H{n(x + w - r)}" stroke="url(#{gid})" stroke-width="1"/>'
        )
    return "".join(out)


def dot_grid(doc: Doc, *, pitch: float = 22, r: float = 0.9, color: str = TEXT_4, opacity: float = 0.35) -> str:
    """Register the portfolio's dot-field pattern; returns its id."""
    pid = doc.uid("dots")
    doc.defs(
        f'<pattern id="{pid}" width="{n(pitch)}" height="{n(pitch)}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{n(pitch / 2)}" cy="{n(pitch / 2)}" r="{n(r)}" fill="{color}" fill-opacity="{n(opacity)}"/>'
        f"</pattern>"
    )
    return pid


def radial(doc: Doc, color: str, *, opacity: float = 0.5, mid: float = 0.35) -> str:
    """Soft radial glow gradient; returns its id."""
    gid = doc.uid("glow")
    doc.defs(
        f'<radialGradient id="{gid}">'
        f'<stop offset="0" stop-color="{color}" stop-opacity="{n(opacity)}"/>'
        f'<stop offset="{n(mid)}" stop-color="{color}" stop-opacity="{n(opacity * 0.35)}"/>'
        f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
    )
    return gid


def grain(doc: Doc, *, opacity: float = 0.05, freq: float = 0.9) -> str:
    """Film-grain overlay filter id (apply to a full-size rect)."""
    fid = doc.uid("grain")
    doc.defs(
        f'<filter id="{fid}" x="0" y="0" width="100%" height="100%">'
        f'<feTurbulence type="fractalNoise" baseFrequency="{n(freq)}" numOctaves="2" stitchTiles="stitch"/>'
        f'<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 {n(opacity)} 0"/>'
        f"</filter>"
    )
    return fid


def clip_round(doc: Doc, x: float, y: float, w: float, h: float, r: float = R_CARD) -> str:
    cid = doc.uid("clip")
    doc.defs(f'<clipPath id="{cid}"><rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}"/></clipPath>')
    return cid


def button(
    doc: Doc,
    x: float,
    y: float,
    label: str,
    *,
    variant: str = "primary",
    size: float = 17,
    h: float = 50,
    pad: float = 26,
    face: str = "sans-650",
) -> tuple[str, float]:
    """Portfolio CTA: ember fill (primary), hairline outline, or underlined link."""
    tw = width(label, face, size)
    w = tw + pad * 2
    _, _, cap = fonts.metrics(face, size)
    ty = y + h / 2 + cap / 2
    if variant == "primary":
        rect = f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{R_CONTROL}" fill="{EMBER}"/>'
        t = doc.text(x + w / 2, ty, label, face=face, size=size, fill=ON_EMBER, anchor="middle")
    elif variant == "outline":
        rect = (
            f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" rx="{R_CONTROL}" '
            f'fill="{BG_0}" stroke="{LINE_2}"/>'
        )
        t = doc.text(x + w / 2, ty, label, face=face, size=size, fill=TEXT_1, anchor="middle")
    else:  # link
        w = tw
        rect = f'<path d="M{n(x)} {n(ty + 5)}H{n(x + tw)}" stroke="{TEXT_2}" stroke-width="1.2"/>'
        t = doc.text(x, ty, label, face="sans-500", size=size, fill=TEXT_1)
    return f"<g>{rect}{t}</g>", w


def arrow_down(x: float, y1: float, y2: float, *, color: str = SIGNAL, head: float = 5) -> str:
    return (
        f'<path d="M{n(x)} {n(y1)}V{n(y2 - head)}" stroke="{color}" stroke-width="1.6"/>'
        f'<path d="M{n(x - head)} {n(y2 - head * 1.4)}L{n(x)} {n(y2)}L{n(x + head)} {n(y2 - head * 1.4)}Z" fill="{color}"/>'
    )


def arrow_right(x1: float, x2: float, y: float, *, color: str = SIGNAL, head: float = 5) -> str:
    return (
        f'<path d="M{n(x1)} {n(y)}H{n(x2 - head)}" stroke="{color}" stroke-width="1.6"/>'
        f'<path d="M{n(x2 - head * 1.4)} {n(y - head)}L{n(x2)} {n(y)}L{n(x2 - head * 1.4)} {n(y + head)}Z" fill="{color}"/>'
    )


def seeded(seed: int):
    """Deterministic PRNG (LCG) so rebuilds produce identical SVGs."""
    state = [seed & 0xFFFFFFFF or 1]

    def rnd() -> float:
        state[0] = (1664525 * state[0] + 1013904223) & 0xFFFFFFFF
        return state[0] / 0xFFFFFFFF

    return rnd
