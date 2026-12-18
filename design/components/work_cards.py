"""Selected work #2-#6 as six half-width cards, plus the "more on GitHub" card.

One `card()` drives every file from data, on a fixed vertical grid, so that the
title, the divider, the metric block and the meta row sit at the same y in
every card and two cards placed side by side at 50% line up exactly.

Anatomy (mirrors the portfolio's work cards):
  media panel (code-drawn, subtly animated illustration, clipped to the card's
  top corners) / title / one-liner / hairline / mono label / big metric + unit /
  chip / caption  ...  role / meta row (chip, status, year) / quiet mono line.

Static attribute values are always the finished state; SMIL intros begin at 0s
and hold their "before" value, CSS keyframes are only used for ambient loops.
"""

from __future__ import annotations

import itertools
import math
import re

import brand
import fonts
from kit import (
    BG_0, BG_1, BG_2, BG_3, DANGER, EMBER, EMBER_HI, GUTTER, HALF_W, HEADING, LINE_1, LINE_2, OK,
    SIGNAL, SIM, TEXT_1, TEXT_2, TEXT_3, TEXT_4, Doc, chip, chip_width, n, seeded, track, width,
    wrap,
)

# ---------------------------------------------------------------------------
# Grid (all values in SVG units; the card is 450 x H with a 5 unit inset)
# ---------------------------------------------------------------------------
W, H = HALF_W, 600
CX, CY = GUTTER, GUTTER                 # card panel origin
CW, CH = W - 2 * GUTTER, H - 2 * GUTTER  # 440 x 590
R = 14                                   # card radius
MH = 176                                 # media panel height
MB = CY + MH                             # media bottom edge
PX = 28                                  # inner horizontal padding
X0 = CX + PX                             # content left edge
TW = CW - 2 * PX                         # content width (384)
XR = X0 + TW                             # content right edge

TITLE_FACE, TITLE_SIZE, TITLE_LS, TITLE_LH = "sans-650", 23, -0.35, 28
ONE_FACE, ONE_SIZE, ONE_LH = "sans-400", 16, 24
LBL_SIZE = 11
MET_FACE, MET_SIZE, MET_LS = "sans-650", 36, -0.9
CAP_FACE, CAP_SIZE, CAP_LH = "sans-400", 13.5, 19.5
GL_FACE, GL_SIZE, GL_LH, GL_GAP = "sans-500", 16, 23, 10
ROLE_SIZE = 14
META_SIZE = 10.5
META_EM = 0.12

Y_T1 = MB + 40                  # title, first baseline (max 2 lines)
Y_O1 = Y_T1 + TITLE_LH + 30     # one-liner, first baseline (max 2 lines)
Y_DIV = Y_O1 + ONE_LH + 21      # hairline
Y_LBL = Y_DIV + 27              # mono metric label
Y_MET = Y_LBL + 45              # big metric baseline
Y_CHIP = Y_MET + 13             # chip top (22 tall)
Y_CAP = Y_CHIP + 22 + 20        # caption, first baseline (max 2 lines)
Y_GL = Y_LBL + 31               # "at a glance" statements, first baseline
GL_IND = 17                     # "at a glance" text indent (ring bullet hangs in it)

CB = CY + CH                    # card bottom edge
Y_ANON = CB - 21                # quiet mono line baseline
Y_META = Y_ANON - 47            # meta row chip top (22 tall)
Y_ROLE = Y_META - 17            # role line baseline

SITE = "https://yuvraj-sachdeva.is-a.dev"


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
_NUM = re.compile(r"^[~₹]?\d[\d.,\-]*[%MK]?$")
_ARTICLE = {"a", "an", "the"}
_WEAK = {"to", "of", "in", "for", "by", "on", "and", "or", "with", "at", "is", "into", "that", "so"}


def balanced(text: str, face: str, size: float, max_w: float, ls: float = 0.0,
             first_w: float | None = None) -> list[str]:
    """Typeset a short block in the fewest lines that fit, choosing the breaks
    a designer would: even line lengths, breaks after , ; : preferred, never a
    line ending on an article or a number cut off from its unit ("1.9 / GB",
    "0.9217 to / 0.9825"), no one-word last line. A "|" in `text` marks a
    preferred break. `first_w` narrows line 1 only (room for the link badge)."""
    hint: set[int] = set()
    words: list[str] = []
    for tok in text.replace("|", " | ").split():
        if tok == "|":
            hint.add(len(words))
        else:
            words.append(tok)
    nw = len(words)
    fw = first_w or max_w

    def w_(s: str) -> float:
        return width(s, face, size, ls)

    for k in range(1, 6):
        best: tuple[float, list[str]] | None = None
        for cuts in itertools.combinations(range(1, nw), k - 1):
            if any(_NUM.match(words[c - 1]) or (words[c - 1] in ("to", "→") and _NUM.match(words[c]))
                   for c in cuts):
                continue
            idx = (0, *cuts, nw)
            lines = [" ".join(words[a:b]) for a, b in zip(idx, idx[1:])]
            ws = [w_(s) for s in lines]
            if any(w > (fw if i == 0 else max_w) for i, w in enumerate(ws)):
                continue
            m = max(ws)
            cost = sum(m - w for w in ws[:-1]) + 0.25 * (m - ws[-1])
            for c in cuts:
                last = words[c - 1]
                if c in hint:
                    cost -= 0.6 * max_w
                if last[-1] in ",;:":
                    cost -= 0.25 * max_w
                if last.lower() in _ARTICLE:
                    cost += 0.4 * max_w
                elif last.lower() in _WEAK:
                    cost += 0.2 * max_w
            if k > 1 and len(lines[-1].split()) == 1:
                cost += 0.3 * max_w
            if best is None or cost < best[0]:
                best = (cost, lines)
        if best:
            return best[1]
    return wrap(text.replace("|", " "), face, size, max_w, ls)


def cap(face: str, size: float) -> float:
    return fonts.metrics(face, size)[2]


def lab(doc: Doc, x: float, y: float, text: str, *, size: float = 10.5, fill: str = TEXT_3,
        em: float = 0.14, anchor: str = "start", face: str = "mono-400", cls: str | None = None) -> str:
    """Mono uppercase label."""
    return doc.text(x, y, text.upper(), face=face, size=size, fill=fill, ls=track(size, em),
                    anchor=anchor, cls=cls)


def lab_w(text: str, size: float = 10.5, em: float = 0.14, face: str = "mono-400") -> float:
    return width(text.upper(), face, size, track(size, em))


def check(x: float, y: float, s: float, color: str, sw: float = 1.6) -> str:
    """A tick centred on (x, y), s = overall size."""
    return (f'<path d="M{n(x - s * .45)} {n(y + s * .02)}L{n(x - s * .12)} {n(y + s * .32)}'
            f'L{n(x + s * .48)} {n(y - s * .34)}" stroke="{color}" stroke-width="{n(sw)}" '
            f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>')


def cross(x: float, y: float, s: float, color: str, sw: float = 1.6) -> str:
    h = s / 2
    return (f'<path d="M{n(x - h)} {n(y - h)}L{n(x + h)} {n(y + h)}M{n(x + h)} {n(y - h)}L{n(x - h)} {n(y + h)}" '
            f'stroke="{color}" stroke-width="{n(sw)}" stroke-linecap="round"/>')


def head_right(x: float, y: float, color: str, s: float = 4.2) -> str:
    """Arrowhead whose tip is at (x, y), pointing right."""
    return f'<path d="M{n(x - s * 1.4)} {n(y - s)}L{n(x)} {n(y)}L{n(x - s * 1.4)} {n(y + s)}Z" fill="{color}"/>'


def bez_len(p0, p1, p2, p3, steps: int = 40) -> float:
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0]
        y = mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]
        pts.append((x, y))
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def s_curve(x1: float, y1: float, x2: float, y2: float, k: float = 0.5):
    """Horizontal-tangent cubic from (x1,y1) to (x2,y2): (d, length)."""
    dx = (x2 - x1) * k
    p = [(x1, y1), (x1 + dx, y1), (x2 - dx, y2), (x2, y2)]
    d = (f"M{n(x1)} {n(y1)}C{n(p[1][0])} {n(p[1][1])} {n(p[2][0])} {n(p[2][1])} {n(x2)} {n(y2)}")
    return d, bez_len(*p)


def pulse(d: str, length: float, color: str = SIGNAL, *, dur: float = 2.6, delay: float = 0.0,
          dash: float = 9, sw: float = 2, cls: str = "run") -> str:
    """A short bright dash travelling along `d` (CSS loop; hidden when static)."""
    dl = min(11.0, dash / max(length, 1) * 100)
    return (f'<path class="{cls}" d="{d}" pathLength="100" stroke="{color}" stroke-width="{n(sw)}" '
            f'stroke-linecap="round" stroke-dasharray="{n(dl)} 300" stroke-dashoffset="12" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>')


RUN_CSS = (
    "@keyframes run{from{stroke-dashoffset:12}to{stroke-dashoffset:-100}}",
    ".run{animation:run 2.6s linear infinite}",
)


def rrect_top(w: float, h: float, r: float) -> str:
    """Path of a w x h rect at the origin with only the top corners rounded."""
    return (f"M0 {n(h)}V{n(r)}A{n(r)} {n(r)} 0 0 1 {n(r)} 0H{n(w - r)}"
            f"A{n(r)} {n(r)} 0 0 1 {n(w)} {n(r)}V{n(h)}Z")


# ---------------------------------------------------------------------------
# Media panel scaffolding (local coordinates: 0..CW x 0..MH)
# ---------------------------------------------------------------------------
def media_bg(doc: Doc, *, glow: tuple[float, float] = (0.86, 1.05), pitch: float = 16) -> str:
    doc.defs(
        f'<pattern id="mdots" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".9" fill="{TEXT_4}" fill-opacity=".5"/></pattern>'
        '<radialGradient id="mfade" cx=".5" cy=".5" r=".7">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        '<stop offset=".7" stop-color="#fff" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="mmask"><rect width="{CW}" height="{MH}" fill="url(#mfade)"/></mask>'
        f'<radialGradient id="mwarm" cx="{glow[0]}" cy="{glow[1]}" r=".75">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".17"/>'
        f'<stop offset=".5" stop-color="#7a3d12" stop-opacity=".06"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
    )
    return (
        f'<rect width="{CW}" height="{MH}" fill="{BG_0}"/>'
        f'<rect width="{CW}" height="{MH}" fill="url(#mwarm)"/>'
        f'<rect width="{CW}" height="{MH}" fill="url(#mdots)" mask="url(#mmask)"/>'
    )


HEAD_Y = 16  # top of the media header row (chips are 20 tall)


def media_head(doc: Doc, tag: str, right: str | None = None, *, right_variant: str = "quiet") -> str:
    """Mono eyebrow at the top-left and an optional chip at the top-right."""
    out = []
    ch = 20
    ty = HEAD_Y + ch / 2 + cap("mono-400", 10.5) / 2
    out.append(lab(doc, 20, ty, tag, fill=TEXT_3))
    if right:
        w = chip_width(right, size=10.5, pad=8, em=0.12)
        svg, _ = chip(doc, CW - 20 - w, HEAD_Y, right, variant=right_variant, size=10.5, h=ch, pad=8, em=0.12)
        out.append(svg)
    return "".join(out)


def head_baseline() -> float:
    return HEAD_Y + 10 + cap("mono-400", 10.5) / 2


# ---------------------------------------------------------------------------
# Media: career-guidance engine
# ---------------------------------------------------------------------------
def media_career(doc: Doc) -> str:
    out = [media_bg(doc, glow=(.9, 1.1)), media_head(doc, "Career map", "Sample")]
    doc.css(
        *RUN_CSS,
        "@keyframes wave{0%,100%{fill:#60636a}8%{fill:#fdca8a}22%{fill:#9598a0}}",
        ".a{animation:wave 4.8s ease-in-out infinite}",
        "@keyframes ring{0%,100%{opacity:.25;transform:scale(.7)}50%{opacity:1;transform:scale(1.15)}}",
        ".flag{transform-box:fill-box;transform-origin:center;animation:ring 2.4s ease-in-out infinite}",
        "@keyframes glow{0%,100%{opacity:.35}50%{opacity:1}}",
        ".gl{animation:glow 3.2s ease-in-out infinite}",
    )
    # 75 answers: 15 x 5 dot field
    cols, rows, pitch, r = 15, 5, 12, 2.3
    gx0, gy0 = 20 + r, 76
    flagged = {(6, 1), (11, 3)}
    for row in range(rows):
        for col in range(cols):
            x, y = gx0 + col * pitch, gy0 + row * pitch
            if (col, row) in flagged:
                out.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{DANGER}"/>')
                out.append(f'<circle class="flag" cx="{n(x)}" cy="{n(y)}" r="5.6" stroke="{DANGER}" '
                           f'stroke-width="1.1" style="animation-delay:{-col * .2:.2f}s"/>')
            else:
                o = col * 0.085 + row * 0.03
                out.append(f'<circle class="a" cx="{n(x)}" cy="{n(y)}" r="{r}" fill="{TEXT_3}" '
                           f'style="animation-delay:{o:.2f}s"/>')
    gx1 = gx0 + (cols - 1) * pitch + r
    yl = gy0 + (rows - 1) * pitch + 27
    out.append(lab(doc, 20, yl, "75 answers", fill=TEXT_3))
    cw = lab_w("Careless", 10.5)
    out.append(f'<circle cx="{n(gx1 - cw - 10)}" cy="{n(yl - 3.6)}" r="3.4" stroke="{DANGER}" stroke-width="1.2"/>')
    out.append(lab(doc, gx1, yl, "Careless", fill=DANGER, anchor="end"))

    # convergence -> ember gate -> ranked bars
    gate_x, gate_y = 232, gy0 + 2 * pitch
    for row in range(rows):
        y = gy0 + row * pitch
        d, L = s_curve(gx1 + 6, y, gate_x - 9, gate_y, .55)
        out.append(f'<path d="{d}" stroke="{LINE_2}" stroke-opacity=".55" stroke-width="1"/>')
        out.append(pulse(d, L, SIGNAL, dur=2.2, delay=-row * .43, dash=7, sw=1.8))
    s = 7.5
    out.append(f'<path d="M{gate_x} {n(gate_y - s)}L{n(gate_x + s)} {gate_y}L{gate_x} {n(gate_y + s)}'
               f'L{n(gate_x - s)} {gate_y}Z" fill="{EMBER}"/>')
    out.append(f'<circle class="gl" cx="{gate_x}" cy="{gate_y}" r="13" fill="url(#cglow)"/>')
    doc.defs(f'<radialGradient id="cglow"><stop offset="0" stop-color="{EMBER}" stop-opacity=".55"/>'
             f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>')

    bx0, bx1 = 274, CW - 20
    bw = bx1 - bx0
    bars = [("Match 01", .88, EMBER, 1), ("Match 02", .56, HEADING, .75), ("Match 03", .31, TEXT_3, .55)]
    for i, (name, f, col, op) in enumerate(bars):
        by = gate_y - 34 + i * 34
        d, L = s_curve(gate_x + 9, gate_y, bx0 - 8, by, .5)
        out.append(f'<path d="{d}" stroke="{LINE_2}" stroke-opacity=".55" stroke-width="1"/>')
        out.append(head_right(bx0 - 3, by, LINE_2, 3))
        out.append(pulse(d, L, SIGNAL, dur=2.2, delay=-.9 - i * .5, dash=7, sw=1.8))
        out.append(lab(doc, bx0, by - 10, name, size=10.5, fill=TEXT_3 if i else TEXT_2))
        out.append(f'<rect x="{bx0}" y="{n(by - 3)}" width="{bw}" height="6" rx="3" fill="{LINE_1}"/>')
        fw = bw * f
        out.append(
            f'<rect x="{bx0}" y="{n(by - 3)}" width="{n(fw)}" height="6" rx="3" fill="{col}" opacity="{op}">'
            f'<animate attributeName="width" values="0;0;{n(fw)}" keyTimes="0;.25;1" dur="1.6s" begin="0s" '
            f'calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1" fill="freeze"/></rect>'
        )
    out.append(f'<circle class="gl" cx="{n(bx0 + bw * .88)}" cy="{n(gate_y - 34)}" r="7" fill="url(#cglow)"/>')
    return "".join(out)


# ---------------------------------------------------------------------------
# Media: Diagnostics Summarizer (biomarker dashboard, sample)
# ---------------------------------------------------------------------------
def media_diagnostics(doc: Doc) -> str:
    out = [media_bg(doc, glow=(.15, 1.15)), media_head(doc, "Biomarker dashboard", "Sample · drawn by code")]
    doc.css(
        "@keyframes scan{0%{transform:translateX(0);opacity:0}8%{opacity:.9}80%{opacity:.9}"
        "88%,100%{transform:translateX(var(--sx));opacity:0}}",
        ".scan{animation:scan 5.5s cubic-bezier(.65,0,.35,1) infinite}",
        "@keyframes hal{0%,100%{opacity:.2}50%{opacity:.75}}",
        ".hal{animation:hal 2.8s ease-in-out infinite}",
    )
    rows = [
        ("Haemoglobin", .30, .70, .20, DANGER),
        ("Glucose (fasting)", .26, .64, .67, EMBER),
        ("HbA1c", .22, .60, .63, EMBER),
        ("Triglycerides", .08, .52, .80, DANGER),
    ]
    tx0, tx1 = 142, 300
    tw = tx1 - tx0
    y0, pitch = 64, 28
    for i, (name, b0, b1, m, col) in enumerate(rows):
        y = y0 + i * pitch
        out.append(doc.text(20, y + 4.5, name, face="sans-500", size=12.5, fill=TEXT_2))
        out.append(f'<rect x="{tx0}" y="{n(y - 2)}" width="{tw}" height="4" rx="2" fill="{LINE_1}"/>')
        out.append(f'<rect x="{n(tx0 + tw * b0)}" y="{n(y - 2)}" width="{n(tw * (b1 - b0))}" height="4" '
                   f'rx="2" fill="{OK}" fill-opacity=".55"/>')
        for b in (b0, b1):
            out.append(f'<path d="M{n(tx0 + tw * b)} {n(y - 5)}V{n(y + 5)}" stroke="{OK}" stroke-opacity=".5"/>')
        mx = tx0 + tw * m
        # marker slides in from the left of the track (static = final spot)
        dx = n(tx0 - mx)
        out.append(
            f'<g><animateTransform attributeName="transform" type="translate" values="{dx} 0;{dx} 0;0 0" '
            f'keyTimes="0;{n(.15 + i * .08)};1" dur="{1.5 + i * .12:.2f}s" begin="0s" calcMode="spline" '
            f'keySplines="0 0 1 1;.16 1 .3 1" fill="freeze"/>'
            f'<circle class="hal" cx="{n(mx)}" cy="{y}" r="7" fill="{col}" fill-opacity=".22" '
            f'style="animation-delay:{-i * .7:.1f}s"/>'
            f'<rect x="{n(mx - 1.4)}" y="{n(y - 8)}" width="2.8" height="16" rx="1.4" fill="{col}"/></g>'
        )
    # scan line sweeping the range bars
    out.append(
        f'<rect class="scan" style="--sx:{tw}px" x="{tx0}" y="{y0 - 14}" width="1.4" '
        f'height="{pitch * 3 + 28}" fill="{SIGNAL}" opacity="0"/>'
    )
    # score gauge
    gcx, gcy, gr = 364, 92, 30
    circ = 2 * math.pi * gr
    arc = circ * .69
    out.append(f'<circle cx="{gcx}" cy="{gcy}" r="{gr + 11}" fill="url(#ggl)"/>')
    doc.defs(f'<radialGradient id="ggl"><stop offset=".55" stop-color="{OK}" stop-opacity=".1"/>'
             f'<stop offset="1" stop-color="{OK}" stop-opacity="0"/></radialGradient>')
    out.append(f'<circle cx="{gcx}" cy="{gcy}" r="{gr}" stroke="{LINE_1}" stroke-width="5"/>')
    out.append(
        f'<circle cx="{gcx}" cy="{gcy}" r="{gr}" stroke="{OK}" stroke-width="5" stroke-linecap="round" '
        f'stroke-dasharray="{n(arc)} {n(circ)}" stroke-dashoffset="0" transform="rotate(-90 {gcx} {gcy})">'
        f'<animate attributeName="stroke-dashoffset" values="{n(arc)};{n(arc)};0" keyTimes="0;.3;1" dur="1.8s" '
        f'begin="0s" calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1" fill="freeze"/></circle>'
    )
    out.append(doc.text(gcx, gcy + cap("sans-650", 25) / 2, "69", face="sans-650", size=25, fill=OK,
                        anchor="middle", ls=-0.5))
    out.append(lab(doc, gcx, gcy + gr + 22, "Overall", size=10.5, fill=TEXT_3, anchor="middle", em=.12))
    out.append(lab(doc, gcx, gcy + gr + 36, "health score", size=10.5, fill=TEXT_3, anchor="middle", em=.12))
    return "".join(out)


# ---------------------------------------------------------------------------
# Media: daily letter
# ---------------------------------------------------------------------------
def media_letter(doc: Doc) -> str:
    out = [media_bg(doc, glow=(.25, 1.1)), media_head(doc, "Daily letter", "Sample")]
    # calendar of mornings, ticking green one by one
    cols, rows = 7, 4
    cell, gap = 20, 5
    pitch = cell + gap
    gx1 = CW - 20
    gx0 = gx1 - (cols * pitch - gap)
    gy0 = 46
    today = 19
    loop = 9.0
    css = [
        "@keyframes now{0%,100%{opacity:.15;transform:scale(.9)}50%{opacity:.9;transform:scale(1.25)}}",
        ".now{transform-box:fill-box;transform-origin:center;animation:now 2.2s ease-in-out infinite}",
    ]
    for k in range(rows * cols):
        c, r = k % cols, k // cols
        x, y = gx0 + c * pitch, gy0 + r * pitch
        base = (f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{cell - 1}" height="{cell - 1}" rx="5" '
                f'fill="{BG_1}" stroke="{LINE_1}"/>')
        out.append(base)
        if k < today:
            a = 4 + k * (70 / today)
            css.append(f"@keyframes k{k}{{0%,{a:.1f}%{{opacity:0}}{a + 2.5:.1f}%,93%{{opacity:1}}100%{{opacity:0}}}}")
            css.append(f".k{k}{{animation:k{k} {loop}s ease-out infinite}}")
            out.append(
                f'<g class="k{k}"><rect x="{n(x + .5)}" y="{n(y + .5)}" width="{cell - 1}" height="{cell - 1}" '
                f'rx="5" fill="{OK}" fill-opacity=".13" stroke="{OK}" stroke-opacity=".55"/>'
                + check(x + cell / 2, y + cell / 2, 9, OK, 1.6) + "</g>"
            )
        elif k == today:
            out.append(
                f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{cell - 1}" height="{cell - 1}" rx="5" '
                f'fill="{EMBER}" fill-opacity=".1" stroke="{EMBER}" stroke-opacity=".85"/>'
                f'<rect class="now" x="{n(x - 2.5)}" y="{n(y - 2.5)}" width="{cell + 5}" height="{cell + 5}" '
                f'rx="7" stroke="{EMBER}" stroke-opacity=".6"/>'
                f'<circle cx="{n(x + cell / 2)}" cy="{n(y + cell / 2)}" r="2.6" fill="{EMBER}"/>'
            )
    doc.css(*css)
    yl = gy0 + rows * pitch - gap + 21
    # legend under the calendar: [tick] SENT ONCE
    sw_ = lab_w("Sent once")
    out.append(lab(doc, gx1, yl, "Sent once", fill=OK, anchor="end"))
    out.append(check(gx1 - sw_ - 11, yl - 3.8, 9, OK, 1.6))

    # envelope + letter
    ex0, ex1, ey0, ey1 = 20, 196, 90, 142
    lx0, lx1, ly0 = 34, 182, 46
    out.append(f'<rect x="{ex0 + .5}" y="{ey0 + .5}" width="{ex1 - ex0 - 1}" height="{ey1 - ey0 - 1}" rx="6" '
               f'fill="{BG_2}" stroke="{LINE_1}"/>')
    letter = [
        f'<rect x="{lx0 + .5}" y="{ly0 + .5}" width="{lx1 - lx0 - 1}" height="{ey1 - ly0 - 10}" rx="5" '
        f'fill="#1d1f25" stroke="{LINE_2}" stroke-opacity=".55"/>',
        doc.text(lx0 + 12, ly0 + 24, "Good morning", face="serif-italic", size=17, fill=EMBER_HI),
    ]
    for i, f in enumerate((.86, .72, .8)):
        letter.append(f'<rect x="{lx0 + 12}" y="{ly0 + 34 + i * 9}" width="{n((lx1 - lx0 - 24) * f)}" height="3" '
                      f'rx="1.5" fill="{TEXT_4}" opacity=".7"/>')
    doc.defs(f'<clipPath id="inenv"><rect x="0" y="0" width="{CW}" height="{ey1 - 3}"/></clipPath>')
    out.append(
        '<g clip-path="url(#inenv)"><g><animateTransform attributeName="transform" type="translate" '
        'values="0 40;0 40;0 0" keyTimes="0;.3;1" dur="1.7s" begin="0s" calcMode="spline" '
        'keySplines="0 0 1 1;.16 1 .3 1" fill="freeze"/>' + "".join(letter) + "</g></g>"
    )
    # envelope front (covers the bottom of the letter) with its flap seams
    mid = (ex0 + ex1) / 2
    out.append(
        f'<path d="M{ex0 + .5} {ey0 + 20}L{n(mid)} {ey0 + 44}L{ex1 - .5} {ey0 + 20}V{ey1 - 6}'
        f'A5.5 5.5 0 0 1 {ex1 - 6} {ey1 - .5}H{ex0 + 6}A5.5 5.5 0 0 1 {ex0 + .5} {ey1 - 6}Z" '
        f'fill="{BG_3}" stroke="{LINE_2}" stroke-opacity=".45"/>'
        f'<path d="M{ex0 + 2} {ey1 - 2}L{n(mid - 14)} {ey0 + 36}M{ex1 - 2} {ey1 - 2}L{n(mid + 14)} {ey0 + 36}" '
        f'stroke="{LINE_2}" stroke-opacity=".35"/>'
        f'<circle cx="{n(mid)}" cy="{ey0 + 44}" r="5" fill="{EMBER}" fill-opacity=".9"/>'
    )
    out.append(lab(doc, 20, yl, "No miss · no repeat", fill=TEXT_2))
    return "".join(out)


# ---------------------------------------------------------------------------
# Media: entity resolution
# ---------------------------------------------------------------------------
def media_entity(doc: Doc) -> str:
    out = [media_bg(doc, glow=(.5, 1.2)), media_head(doc, "Entity resolution", "Sample")]
    doc.css(*RUN_CSS)
    # three columns of records; each column holds one variant of entities A, B, C plus a loner
    A, B, C = EMBER, SIGNAL, SIM
    colsx = [20, 164, 308]
    tw_, th = 112, 22
    rows_y = [46, 76, 106, 136]
    data = [
        [("Müller GmbH", A), ("Peña y Cía", C), ("Øster AS", None), ("Sté Lumière", B)],
        [("STE LUMIERE", B), ("MUELLER GMBH", A), ("PENA Y CIA", C), ("Brandt KG", None)],
        [("Çelik Ltd", None), ("Lumière SA", B), ("Mueller GmbH", A), ("Peña & Cía.", C)],
    ]
    pos: dict[str, list[tuple[float, float]]] = {A: [], B: [], C: []}
    tiles = []
    for ci, col in enumerate(data):
        x = colsx[ci]
        for ri, (name, c) in enumerate(col):
            y = rows_y[ri]
            stroke = c or LINE_1
            so = ".55" if c else "1"
            tiles.append(
                f'<rect x="{x + .5}" y="{y + .5}" width="{tw_ - 1}" height="{th - 1}" rx="5" fill="{BG_2}" '
                f'stroke="{stroke}" stroke-opacity="{so}"/>'
            )
            if c:
                tiles.append(f'<rect x="{x + 5}" y="{y + 6}" width="2.4" height="{th - 12}" rx="1.2" fill="{c}"/>')
                pos[c].append((x, y + th / 2))
            tiles.append(doc.text(x + 13, y + th / 2 + cap("mono-400", 10.5) / 2, name, face="mono-400",
                                  size=10.5, fill=TEXT_1 if c else TEXT_4, ls=0.1))
    links = []
    for k, (c, pts) in enumerate(pos.items()):
        for j in range(len(pts) - 1):
            (xa, ya), (xb, yb) = pts[j], pts[j + 1]
            d, L = s_curve(xa + tw_, ya, xb, yb, .5)
            links.append(f'<path d="{d}" stroke="{c}" stroke-opacity=".5" stroke-width="1.2"/>')
            links.append(pulse(d, L, c, dur=2.4, delay=-(k * .8 + j * 1.2), dash=8, sw=2))
    out += links + tiles

    return "".join(out)


# ---------------------------------------------------------------------------
# Media: lead-capture site
# ---------------------------------------------------------------------------
def pill(doc: Doc, x: float, cy: float, w: float, title: str, sub: str, *, stroke: str = LINE_2,
         so: float = .9, fill: str = BG_1, h: float = 40) -> str:
    return (
        f'<g><rect x="{n(x + .5)}" y="{n(cy - h / 2 + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" '
        f'rx="{n(h / 2 - .5)}" fill="{fill}" stroke="{stroke}" stroke-opacity="{n(so)}"/>'
        + doc.text(x + w / 2, cy - 1.5, title, face="sans-650", size=13, fill=TEXT_1, anchor="middle")
        + doc.text(x + w / 2, cy + 12, sub, face="mono-400", size=10.5, fill=TEXT_3, anchor="middle",
                   ls=track(10.5, .06))
        + "</g>"
    )


def media_leadcapture(doc: Doc) -> str:
    out = [media_bg(doc, glow=(.9, 1.15)), media_head(doc, "Two paths, one lead")]
    loop = 8.0
    doc.css(
        *RUN_CSS,
        # the outage window: ~45%..88% of the loop
        "@keyframes out{0%,40%{opacity:0}46%,86%{opacity:1}92%,100%{opacity:0}}",
        "@keyframes inn{0%,40%{opacity:1}46%,86%{opacity:0}92%,100%{opacity:1}}",
        f".out{{animation:out {loop}s ease-in-out infinite;animation-delay:-2.2s}}",
        f".inn{{animation:inn {loop}s ease-in-out infinite;animation-delay:-2.2s}}",
        "@keyframes kept{0%,100%{opacity:.25;transform:scale(.92)}50%{opacity:.85;transform:scale(1.06)}}",
        ".kept{transform-box:fill-box;transform-origin:center;animation:kept 2.6s ease-in-out infinite}",
    )
    cy = 100
    fx, fw = 20, 92
    sx, sw = 162, 104
    kx, kw = CW - 20 - 116, 116
    y_save, y_mail = 62, 138
    # form node
    out.append(pill(doc, fx, cy, fw, "Form", "filled in"))
    # split
    d1, L1 = s_curve(fx + fw, cy, sx - 2, y_save, .55)
    d2, L2 = s_curve(fx + fw, cy, sx - 2, y_mail, .55)
    out.append(f'<path d="{d1}" stroke="{SIGNAL}" stroke-opacity=".55" stroke-width="1.4"/>' + head_right(sx - 1, y_save, SIGNAL, 3.6))
    out.append(f'<path d="{d2}" stroke="{SIGNAL}" stroke-opacity=".55" stroke-width="1.4"/>' + head_right(sx - 1, y_mail, SIGNAL, 3.6))
    out.append(pulse(d1, L1, SIGNAL, dur=2.0, delay=0))
    out.append(pulse(d2, L2, SIGNAL, dur=2.0, delay=0))
    # save path (always green) and email path (periodically down)
    out.append(pill(doc, sx, y_save, sw, "Save", "to database", stroke=OK, so=.7))
    # The email pill keeps its text; the outage is a red wash over it, a broken
    # join and an OUTAGE label, so nothing ever cross-fades text over text.
    # Static (no animation) state = the outage frame, which tells the whole story.
    out.append(pill(doc, sx, y_mail, sw, "Email", "to inbox", stroke=LINE_2, so=.9))
    hp = 40
    out.append(f'<rect class="out" x="{sx + .5}" y="{n(y_mail - hp / 2 + .5)}" width="{sw - 1}" height="{hp - 1}" '
               f'rx="{n(hp / 2 - .5)}" fill="{DANGER}" fill-opacity=".09" stroke="{DANGER}" stroke-opacity=".9"/>')
    # joins into LEAD KEPT
    j1, J1 = s_curve(sx + sw, y_save, kx - 2, cy - 7, .55)
    j2, J2 = s_curve(sx + sw, y_mail, kx - 2, cy + 7, .55)
    out.append(f'<path d="{j1}" stroke="{OK}" stroke-opacity=".75" stroke-width="1.4"/>' + head_right(kx - 1, cy - 7, OK, 3.6))
    out.append(pulse(j1, J1, OK, dur=2.0, delay=-1.0))
    out.append(f'<g class="inn" opacity="0"><path d="{j2}" stroke="{SIGNAL}" stroke-opacity=".55" stroke-width="1.4"/>'
               + head_right(kx - 1, cy + 7, SIGNAL, 3.6) + pulse(j2, J2, SIGNAL, dur=2.0, delay=-1.0) + "</g>")
    mx, my = (sx + sw + kx) / 2, (y_mail + cy + 7) / 2
    out.append(f'<g class="out"><path d="{j2}" stroke="{DANGER}" stroke-opacity=".8" stroke-width="1.4" '
               f'stroke-dasharray="3 4"/>'
               f'<circle cx="{n(mx)}" cy="{n(my)}" r="8" fill="{BG_0}" stroke="{DANGER}"/>'
               + cross(mx, my, 6, DANGER, 1.5)
               + lab(doc, mx + 8, y_mail + 13, "Outage", fill=DANGER, anchor="middle")
               + "</g>")
    # LEAD KEPT
    out.append(f'<rect class="kept" x="{kx - 4}" y="{cy - 24}" width="{kw + 8}" height="48" rx="24" '
               f'stroke="{OK}" stroke-opacity=".5"/>')
    out.append(pill(doc, kx, cy, kw, "Lead kept", "either path", stroke=OK, so=.9, fill="#0d1a13"))
    return "".join(out)


# ---------------------------------------------------------------------------
# Media: more on GitHub
# ---------------------------------------------------------------------------
def media_more(doc: Doc) -> str:
    out = [media_bg(doc, glow=(.5, .55), pitch=14), media_head(doc, "More work")]
    doc.css(
        "@keyframes spin{to{transform:rotate(360deg)}}",
        ".spin{transform-box:fill-box;transform-origin:center;animation:spin 48s linear infinite}",
        ".spin2{transform-box:fill-box;transform-origin:center;animation:spin 70s linear infinite reverse}",
        "@keyframes tw{0%,100%{opacity:0}45%{opacity:0}55%{opacity:1}70%{opacity:.15}}",
        ".tw{animation:tw var(--d) ease-in-out infinite;animation-delay:var(--o);opacity:0}",
    )
    cx, cy = CW / 2, MH / 2 + 8
    doc.defs(
        f'<radialGradient id="halo"><stop offset="0" stop-color="{EMBER}" stop-opacity=".28"/>'
        f'<stop offset=".45" stop-color="{EMBER}" stop-opacity=".08"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    out.append(f'<circle cx="{cx}" cy="{cy}" r="90" fill="url(#halo)"/>')
    rnd = seeded(450)
    for _ in range(26):
        x = 14 + int(rnd() * 30) * 14 + 7 - 14
        y = 7 + int(rnd() * 12) * 14
        if (abs(x - cx) < 70 and abs(y - cy) < 60) or (y < 44 and x < 230):
            continue
        d = 4 + rnd() * 5
        out.append(f'<circle class="tw" style="--d:{d:.2f}s;--o:{-rnd() * d:.2f}s" cx="{x}" cy="{y}" r="1.5" fill="{EMBER}"/>')
    # two orbit rings carrying six embers, one per case study in this section
    for rad, cls, dash, sig, a0 in ((52, "spin", "2 4", 3, .6), (74, "spin2", "1.5 6", 3, 1.6)):
        dots = "".join(
            f'<circle cx="{n(cx + rad * math.cos(a))}" cy="{n(cy + rad * math.sin(a))}" r="2.4" '
            f'fill="{EMBER_HI if k == 0 else EMBER}" opacity="{1 if k == 0 else .6}"/>'
            for k, a in enumerate(2 * math.pi * (i / sig) + a0 for i in range(sig))
        )
        # an invisible ring just outside the riders keeps the fill-box centred
        # on (cx, cy), so the rotation never wobbles
        out.append(f'<g class="{cls}"><circle cx="{cx}" cy="{cy}" r="{rad + 3}"/>'
                   f'<circle cx="{cx}" cy="{cy}" r="{rad}" stroke="{LINE_2}" '
                   f'stroke-opacity=".7" stroke-dasharray="{dash}"/>{dots}</g>')
    size = 56
    out.append(f'<circle cx="{cx}" cy="{cy}" r="34" fill="{BG_0}" stroke="{LINE_1}"/>')
    out.append(brand.mark(cx - size / 2, cy - size / 2, size))
    return "".join(out)


# ---------------------------------------------------------------------------
# The card
# ---------------------------------------------------------------------------
def card(d: dict) -> str:
    doc = Doc(W, H, d["alt_title"], d["desc"])
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".6" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
        f'<clipPath id="mclip"><path d="{rrect_top(CW, MH, R)}"/></clipPath>'
        '<linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".16"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<radialGradient id="foot" cx=".5" cy="1.15" r=".75">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".07"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    out = [
        f'<rect x="{CX}" y="{CY}" width="{CW}" height="{CH}" rx="{R}" fill="{BG_1}"/>',
        f'<rect x="{CX}" y="{CY}" width="{CW}" height="{CH}" rx="{R}" fill="url(#foot)"/>',
        f'<g transform="translate({CX} {CY})" clip-path="url(#mclip)">{d["media"](doc)}</g>',
        f'<path d="M{CX} {n(MB - .5)}H{CX + CW}" stroke="{LINE_1}"/>',
    ]

    # title + one-liner
    # line 1 leaves room for the link badge; line 2 runs under it
    t_lines = balanced(d["title"], TITLE_FACE, TITLE_SIZE, TW, TITLE_LS, first_w=TW - 46)
    assert len(t_lines) <= 2, (d["file"], t_lines)
    for i, line in enumerate(t_lines):
        out.append(doc.text(X0, Y_T1 + i * TITLE_LH, line, face=TITLE_FACE, size=TITLE_SIZE, fill=HEADING,
                            ls=TITLE_LS))
    o_lines = balanced(d["one"], ONE_FACE, ONE_SIZE, TW)
    assert len(o_lines) <= 2, (d["file"], o_lines)
    for i, line in enumerate(o_lines):
        out.append(doc.text(X0, Y_O1 + i * ONE_LH, line, face=ONE_FACE, size=ONE_SIZE, fill=TEXT_2))
    out.append(f'<path d="M{X0} {n(Y_DIV + .5)}H{XR}" stroke="{LINE_1}"/>')
    out.append(link_badge(doc, XR - 15, Y_T1 - cap(TITLE_FACE, TITLE_SIZE) / 2))

    # metric block or "at a glance"
    out.append(lab(doc, X0, Y_LBL, d["label"], size=LBL_SIZE, em=.16))
    if "metric" in d:
        v = d["metric"]
        vw = width(v, MET_FACE, MET_SIZE, MET_LS)
        out.append(doc.text(X0, Y_MET, v, face=MET_FACE, size=MET_SIZE, fill="url(#silver)", ls=MET_LS))
        out.append(glint(doc, X0, Y_MET, v, vw, d.get("glint", 2.0)))
        if d.get("unit"):
            out.append(doc.text(X0 + vw + 8, Y_MET, d["unit"], face="sans-400", size=16, fill=TEXT_2))
        svg, _ = chip(doc, X0, Y_CHIP, d["chip"], variant="outline", size=10.5, h=22, pad=9, em=.12)
        out.append(svg)
        c_lines = balanced(d["caption"], CAP_FACE, CAP_SIZE, TW)
        assert len(c_lines) <= 2, (d["file"], c_lines)
        for i, line in enumerate(c_lines):
            out.append(doc.text(X0, Y_CAP + i * CAP_LH, line, face=CAP_FACE, size=CAP_SIZE, fill=TEXT_3))
        assert Y_CAP + (len(c_lines) - 1) * CAP_LH + 14 < Y_ROLE - 14
    else:
        y = Y_GL
        bx = X0 + 5
        tx = X0 + GL_IND
        for st in d["glance"]:
            lines = balanced(st, GL_FACE, GL_SIZE, TW - GL_IND)
            out.append(f'<circle cx="{bx}" cy="{n(y - cap(GL_FACE, GL_SIZE) / 2)}" r="4" stroke="{EMBER}" '
                       f'stroke-width="1.5"/>')
            for i, line in enumerate(lines):
                out.append(doc.text(tx, y + i * GL_LH, line, face=GL_FACE, size=GL_SIZE, fill=TEXT_1))
            y += len(lines) * GL_LH + GL_GAP
        assert y - GL_GAP - GL_LH + 14 < Y_ROLE - 14, d["file"]

    # bottom block, pinned
    out.append(d.get("bottom", meta_block)(doc, d))
    # border + top edge light drawn last so the media never covers them
    out.append(
        f'<rect x="{CX + .5}" y="{CY + .5}" width="{CW - 1}" height="{CH - 1}" rx="{R - .5}" stroke="{LINE_1}"/>'
        f'<path d="M{CX + R} {CY + 1}H{CX + CW - R}" stroke="url(#edge)"/>'
    )
    doc.add(*out)
    return doc.render()


def link_badge(doc: Doc, cx: float, cy: float) -> str:
    """Small round 'open' badge with an ember north-east arrow (drawn, mono has no arrows)."""
    a = 4.2
    return (
        f'<circle cx="{n(cx)}" cy="{n(cy)}" r="15" fill="{BG_2}" stroke="{LINE_1}"/>'
        f'<path d="M{n(cx - a)} {n(cy + a)}L{n(cx + a)} {n(cy - a)}M{n(cx - a + 1.5)} {n(cy - a)}H{n(cx + a)}'
        f'V{n(cy + a - 1.5)}" stroke="{EMBER}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def glint(doc: Doc, x: float, y: float, text: str, tw_: float, begin: float) -> str:
    """The hero's light band, sweeping across the big metric every few seconds.
    Static state: the band sits off to the left, so nothing shows."""
    doc.defs(
        f'<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="{n(x - 160)}" y1="0" x2="{n(x - 40)}" y2="40">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{EMBER_HI}" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" '
        f'values="0 0;0 0;{n(tw_ + 220)} 0;{n(tw_ + 220)} 0" keyTimes="0;.6;.85;1" dur="9s" '
        f'begin="{begin}s" repeatCount="indefinite"/></linearGradient>'
    )
    return doc.text(x, y, text, face=MET_FACE, size=MET_SIZE, fill="url(#shine)", ls=MET_LS)


def meta_block(doc: Doc, d: dict) -> str:
    out = []
    # "Lead engineer (48 of 50 commits), ..." -> role name in TEXT_1 semibold,
    # the rest in TEXT_2, like the featured card's role line
    role = d["role"]
    cut = min(i for i in (role.find(" ("), role.find(", "), len(role)) if i >= 0)
    name, rest = role[:cut], role[cut:]
    assert width(name, "sans-650", ROLE_SIZE) + width(rest, "sans-400", ROLE_SIZE) <= TW, role
    out.append(doc.runs(X0, Y_ROLE, [
        {"text": name, "face": "sans-650", "size": ROLE_SIZE, "fill": TEXT_1},
        {"text": rest, "face": "sans-400", "size": ROLE_SIZE, "fill": TEXT_2},
    ]))
    svg, cw = chip(doc, X0, Y_META, d["tag"], variant="outline", size=META_SIZE, h=22, pad=9, em=META_EM)
    out.append(svg)
    ty = Y_META + 11 + cap("mono-400", META_SIZE) / 2
    x = X0 + cw + 12
    status = d["status"]
    if status.startswith("LIVE"):
        out.append(f'<circle cx="{n(x + 3)}" cy="{n(ty - 3.6)}" r="3" fill="{OK}">'
                   '<animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>')
        x += 13
    out.append(lab(doc, x, ty, status, size=META_SIZE, fill=TEXT_2, em=META_EM))
    sw_ = lab_w(status, META_SIZE, META_EM)
    out.append(lab(doc, XR, ty, d["year"], size=META_SIZE, fill=TEXT_3, em=META_EM, anchor="end"))
    assert x + sw_ + 16 < XR - lab_w(d["year"], META_SIZE, META_EM), (d["file"], status)
    if d.get("anon"):
        out.append(lab(doc, X0, Y_ANON, "Details anonymised", size=META_SIZE, fill=TEXT_3, em=META_EM))
    return "".join(out)


def more_block(doc: Doc, d: dict) -> str:
    """Bottom of the 'more' card: an ember link button where the meta row sits."""
    out = []
    label = "See more on GitHub"
    size = 15
    tw_ = width(label, "sans-650", size)
    aw = width(" →", "sans-650", size)
    h = 42
    y = Y_META + 22 - h  # bottom edge on the meta chip's bottom, like the partner card
    bw = tw_ + aw + 40
    out.append(f'<rect x="{X0 + .5}" y="{n(y + .5)}" width="{n(bw - 1)}" height="{h - 1}" rx="8" '
               f'fill="{EMBER}" fill-opacity=".08" stroke="{EMBER}" stroke-opacity=".7"/>')
    doc.css("@keyframes nudge{0%,60%,100%{transform:translateX(0)}75%{transform:translateX(3px)}}",
            ".nudge{animation:nudge 3.2s ease-in-out infinite}")
    ty = y + h / 2 + cap("sans-650", size) / 2
    out.append(doc.text(X0 + 20, ty, label, face="sans-650", size=size, fill=EMBER))
    out.append(f'<g class="nudge">' + doc.text(X0 + 20 + tw_ + 5, ty, "→", face="sans-650", size=size, fill=EMBER) + "</g>")
    out.append(lab(doc, X0, Y_ANON, "github.com/Yuvii2109", size=META_SIZE, fill=TEXT_3, em=META_EM))
    return "".join(out)


# ---------------------------------------------------------------------------
# Data (facts only from the brief)
# ---------------------------------------------------------------------------
CARDS = [
    dict(
        file="work-career.svg", glint=0.6,
        url=f"{SITE}/work/career-engine",
        title="A career-guidance engine for Class 9-10 students",
        one="Turns 75 answers into a calibrated career map, and spots careless answering.",
        label="Career-model file size",
        metric="~60 MB → 28.6 KB",
        chip="Measured",
        caption="after replacing a random forest that needed about 1.9 GB of RAM on a 512 MB host",
        role="Lead engineer (48 of 50 commits), college team project",
        tag="College", status="LIVE · NOT LINKED", year="2026", anon=True,
        media=media_career,
        alt_title="A career-guidance engine for Class 9-10 students",
        desc="Turns 75 answers into a calibrated career map and spots careless answering. Career-model file size "
             "went from about 60 MB to 28.6 KB (measured), after replacing a random forest that needed about "
             "1.9 GB of RAM on a 512 MB host. Lead engineer, 48 of 50 commits; college team project, live, 2026.",
    ),
    dict(
        file="work-diagnostics.svg",
        url=f"{SITE}/work/lab-report-explainer",
        title="Diagnostics Summarizer: lab reports explained",
        one="Explains lab reports, with range bars drawn by code, not the model.",
        label="At a glance",
        glance=["In the clinic build, the range bars and the 0-100 score are computed in Python, never by the model."],
        role="Developer (12 of 13 commits; the clinic version 2 of 2)",
        tag="Personal", status="LIVE · NOT LINKED", year="2026",
        media=media_diagnostics,
        alt_title="Diagnostics Summarizer: lab reports explained",
        desc="Explains lab reports, with range bars drawn by code, not the model. In the clinic build, the range "
             "bars and the 0-100 score are computed in Python, never by the model. Illustration: a sample "
             "biomarker dashboard with an overall health score of 69. Developer, 12 of 13 commits; personal, live, 2026.",
    ),
    dict(
        file="work-letter.svg", glint=2.4,
        url=f"{SITE}/work/daily-letter",
        title="A daily letter that must never fail or repeat",
        one="One reader, ₹0 budget, zero tolerance for a missed or repeated morning.",
        label="Automated tests passing in CI",
        metric="2,209", unit="tests",
        chip="Count",
        caption="in 170 files, 86.44% statement coverage; CI run 44791503578",
        role="Sole engineer (49 of 49 commits), family project",
        tag="Family", status="PRIVATE · NOT LINKABLE", year="2026", anon=True,
        media=media_letter,
        alt_title="A daily letter that must never fail or repeat",
        desc="One reader, zero-rupee budget, zero tolerance for a missed or repeated morning. 2,209 automated tests "
             "passing in CI, in 170 files with 86.44% statement coverage. Sole engineer, 49 of 49 commits; "
             "family project, private, 2026.",
    ),
    dict(
        file="work-entity.svg", glint=4.2,
        url=f"{SITE}/work/entity-resolution",
        title="Matching 1.73M multilingual records in about 45 hours",
        one="Led a team of four: 0.9217 to 0.9825 in about 45 hours.",
        label="Public-leaderboard macro F0.5",
        metric="0.9217 → 0.9825", unit="F0.5",
        chip="Measured",
        caption="on the public leaderboard;|1.73M business records across three countries",
        role="Team lead, ML Challenge 2026",
        tag="Team", status="COMPETITION ENTRY · WRITE-UP", year="2026", anon=True,
        media=media_entity,
        alt_title="Matching 1.73M multilingual records in about 45 hours",
        desc="Led a team of four in an entity-resolution competition: public-leaderboard macro F0.5 went from 0.9217 "
             "to 0.9825 (measured) in about 45 hours, across 1.73M business records in three countries. Team lead, "
             "ML Challenge 2026; competition entry with a write-up, 2026.",
    ),
    dict(
        file="work-leadcapture.svg",
        url=f"{SITE}/work/study-abroad-site",
        title="A lead-capture site for a study-abroad consultancy",
        one="A mail outage can’t lose a lead.",
        label="At a glance",
        glance=[
            "The lead is saved and emailed at the same time, so either path alone keeps it.",
            "The visitor is asked to retry only|when both paths fail, with the form still filled in.",
        ],
        role="Sole developer (10 of 10 commits), client project",
        tag="Client", status="LIVE ON THE CLIENT’S DOMAIN", year="2026", anon=True,
        media=media_leadcapture,
        alt_title="A lead-capture site for a study-abroad consultancy",
        desc="A mail outage can't lose a lead: each lead is saved and emailed at the same time, so either path alone "
             "keeps it, and the visitor is asked to retry only when both paths fail, with the form still filled in. "
             "Sole developer, 10 of 10 commits; freelance client project, live on the client's domain, 2026.",
    ),
    dict(
        file="work-more.svg", glint=6.0,
        url="https://github.com/Yuvii2109",
        title="Some of my work is private or client-owned.",
        one="Happy to walk through it in a conversation.",
        label="Selected work",
        metric="6", unit="case studies",
        chip="Count",
        caption="Each one lays out the rules, the checks and the limits, not just the results.",
        bottom=more_block,
        media=media_more,
        alt_title="See more on GitHub",
        desc="Some of my work is private or client-owned. Happy to walk through it in a conversation. "
             "Six case studies, each laying out the rules, the checks and the limits. See more on GitHub.",
    ),
]


def build() -> dict[str, str]:
    return {c["file"]: card(c) for c in CARDS}
