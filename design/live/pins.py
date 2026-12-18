"""Pinned repositories as half cards: pin-1.svg ... pin-N.svg (N <= 6).

Each card is 450 x H (identical H for every pin, so two cards placed side by
side at 50% line up), drawn in the portfolio's card language: BG_1 panel,
LINE_1 hairline, radius 14, 5-unit transparent inset.

Anatomy, top to bottom:
  mono eyebrow "PINNED · 01" + the owner/name path (+ FORK / ARCHIVED chips)
  the repo name, big (shrinks to fit, or wraps to two measured lines), with
  the ember link badge beside it
  the description, if it says something (empty or junk ones are dropped,
  never replaced by made-up text)
  the repo's voiceprint: a waveform generated from a hash of the repo's name,
  mirrored about a centre axis and lit on the site's dot grid. Mirrored on
  purpose, so it reads as an identity mark and never as an activity chart
  (it is not data). It takes whatever room the text leaves, so a card
  without a description is carried by its visual.
  meta row: language dot + name, stars, forks, "UPDATED 18 DEC 2026" (from
  pushed; a pulsing green dot when pushed in the 7 days before the snapshot).

Motion is CSS only, and nothing is hidden at t=0, so the first frame, renderers
without animation and prefers-reduced-motion all show the finished card. A slow
scan line reads the voiceprint, two points ride its edges and the envelope dots
glint as it passes. The pins start one after another, 2s apart (a relay through
the grid), so six cards never sweep in lockstep. Archived repos stay still.
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from datetime import date

import fonts
from kit import (
    BG_1, BG_2, BRAND, EMBER, EMBER_HI, GUTTER, HALF_W, HEADING, LINE_1, OK, R_CARD, SIGNAL,
    SIM, TEXT_1, TEXT_2, TEXT_3, TEXT_4, Doc, chip, chip_width, n, seeded, track, width,
)

# ---------------------------------------------------------------------------
# Grid
# ---------------------------------------------------------------------------
W, H = HALF_W, 244
CX = CY = GUTTER
CW, CH = W - 2 * GUTTER, H - 2 * GUTTER
R = R_CARD
PX = 24
X0, XR = CX + PX, CX + CW - PX
TW = XR - X0

MONO = "mono-400"
LBL = 10.5
EB_EM = 0.16
Y_EB = 37                      # eyebrow baseline

NAME_FACE, NAME_LS_EM = "sans-650", -0.015
NAME_MAX, NAME_MIN1, NAME_MAX2, NAME_MIN2 = 24, 19, 22, 16
NAME_HARD = 18                 # size for names with no usable break
Y_NAME = Y_EB + 39             # name, first baseline
BADGE_R = 15
BADGE_ROOM = 2 * BADGE_R + 14  # line 1 of the name leaves room for the badge

DESC_FACE, DESC_SIZE, DESC_LH = "sans-400", 14.5, 21
DESC_GAP = 25                  # last name baseline -> first description baseline

Y_META = CY + CH - 22          # meta row baseline
Y_RULE = Y_META - 25           # hairline over the meta row
PITCH = 9                      # dot field pitch
BAND_GAP = 18                  # clear space between the text and the field
BAND_FOOT = 10                 # clear space between the field and the hairline
BAND_MAX = 96                  # tallest voiceprint (both halves)

T_START = 0.6                  # first scan of pin 1 (nothing is hidden before it)
T_STAGGER = 2.0                # each next pin starts this much later (6 x 2s = one period: a relay)
T_LOOP = 12.0                  # scan period
T_SCAN = 0.32                  # fraction of the period the scan needs to cross (3.8s)

LANG_ACCENT = {
    "Python": SIGNAL,
    "Java": EMBER,
    "TypeScript": SIM,
    "JavaScript": OK,
    "Jupyter Notebook": BRAND,
}


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _cap(face: str, size: float) -> float:
    return fonts.metrics(face, size)[2]


def _mono(doc: Doc, x, y, text, *, fill=TEXT_3, size=LBL, em=EB_EM, anchor="start", face=MONO, upper=True):
    t = text.upper() if upper else text
    return doc.text(x, y, t, face=face, size=size, fill=fill, ls=track(size, em), anchor=anchor)


def _mono_w(text: str, size: float = LBL, em: float = EB_EM, face: str = MONO, upper: bool = True) -> float:
    t = text.upper() if upper else text
    return width(t, face, size, track(size, em))


def _ellipsize(text: str, face: str, size: float, ls: float, max_w: float) -> str:
    if width(text, face, size, ls) <= max_w:
        return text
    while text and width(text + "…", face, size, ls) > max_w:
        text = text[:-1]
    return text.rstrip(" -_./,;:") + "…"


def _compact(v: int) -> str:
    if v < 1000:
        return str(v)
    if v < 10000:
        return f"{v / 1000:.1f}".rstrip("0").rstrip(".") + "k"
    if v < 1_000_000:
        return f"{v // 1000}k"
    return f"{v / 1_000_000:.1f}".rstrip("0").rstrip(".") + "M"


def _date(d: date) -> str:
    return f"{d.day} {d.strftime('%b').upper()} {d.year}"


def _hex(c: str) -> tuple[float, float, float] | None:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (c or "").strip())
    if not m:
        return None
    v = m.group(1)
    return tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _lum(rgb: tuple[float, float, float]) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _lift(c: str, floor: float = 0.3) -> str:
    """GitHub's linguist colours include near-blacks (#563d7c CSS, #00add8 is fine).
    Mix towards white until the colour reads on the near-black card."""
    rgb = _hex(c)
    if rgb is None:
        return TEXT_2
    t = 0.0
    while t < 1 and _lum(tuple(v + (1 - v) * t for v in rgb)) < floor:
        t += 0.05
    r, g, b = (round((v + (1 - v) * t) * 255) for v in rgb)
    return f"#{r:02x}{g:02x}{b:02x}"


def _accent(p: dict) -> str:
    if p.get("archived"):
        return TEXT_3
    lang = p.get("language")
    if not lang:
        return HEADING
    if lang in LANG_ACCENT:
        return LANG_ACCENT[lang]
    return _lift(p.get("language_color") or "")


def _seed(p: dict) -> int:
    return int(hashlib.sha256(p["full_name"].lower().encode()).hexdigest()[:8], 16)


# ---------------------------------------------------------------------------
# Description: say something real, or say nothing
# ---------------------------------------------------------------------------
_URL = re.compile(r"(https?://|www\.)\S+", re.I)
_SHORTCODE = re.compile(r":[a-z0-9_+\-]+:", re.I)
_DANGLING = " -–—:|/→>»,;·"


def _clean_desc(text: str) -> str:
    """Strip links, emoji and shortcodes. Drop text that only pointed at a
    link ("Visit through -") or is too thin to describe anything."""
    t = _URL.sub("", text or "")
    t = _SHORTCODE.sub("", t)
    t = "".join(ch for ch in t if unicodedata.category(ch) not in ("So", "Cs", "Co", "Cn")
                and ch not in "\u200d\ufe0f\ufe0e")
    t = " ".join(t.split())
    dangling = t != t.rstrip(_DANGLING)
    t = t.rstrip(_DANGLING).strip()
    words = [w for w in t.split() if any(c.isalpha() for c in w)]
    if not words:
        return ""
    # a sentence cut off before its link ("Visit through -", "Live at:") is a pointer, not a description
    if dangling and len(words) < 5:
        return ""
    if len(t) < 3:
        return ""
    return t


def _two_lines(text: str, face: str, size: float, max_w: float) -> list[str]:
    """Up to two lines, balanced when two are needed, an ellipsis if more would be."""
    if width(text, face, size) <= max_w:
        return [text]
    words = text.split()
    best = None
    for k in range(1, len(words)):
        a, b = " ".join(words[:k]), " ".join(words[k:])
        wa, wb = width(a, face, size), width(b, face, size)
        if wa <= max_w and wb <= max_w:
            cost = abs(wa - wb) + (0.25 * max_w if len(words) - k == 1 else 0)
            if best is None or cost < best[0]:
                best = (cost, [a, b])
    if best:
        return best[1]
    # too long for two lines: fill line one, ellipsize line two
    line1 = ""
    k = 0
    while k < len(words) and width(f"{line1} {words[k]}".strip(), face, size) <= max_w:
        line1 = f"{line1} {words[k]}".strip()
        k += 1
    if not line1:  # one enormous word
        return [_ellipsize(text, face, size, 0, max_w)]
    rest = " ".join(words[k:])
    return [line1, _ellipsize(rest, face, size, 0, max_w)]


# ---------------------------------------------------------------------------
# Name: one line if it fits at a readable size, else two measured lines
# ---------------------------------------------------------------------------
def _breaks(name: str) -> list[tuple[int, int]]:
    """Break candidates as (index, penalty): after - _ . or a space, then camelCase / digit joins."""
    out = []
    for i in range(1, len(name)):
        a, b = name[i - 1], name[i]
        if a in "-_.":
            out.append((i, 0))
        elif b == " ":
            continue
        elif a == " ":
            out.append((i, 0))
        elif a.islower() and b.isupper():
            out.append((i, 1))
        elif a.isalpha() != b.isalpha() and (a.isdigit() or b.isdigit()):
            out.append((i, 2))
    return out


def _name_layout(name: str) -> tuple[float, list[str]]:
    w1 = TW - BADGE_ROOM

    def wn(t: str, s: float) -> float:
        return width(t, NAME_FACE, s, s * NAME_LS_EM)

    s = NAME_MAX
    while s >= NAME_MIN1:
        if wn(name, s) <= w1:
            return s, [name]
        s -= 0.5
    cands = _breaks(name)
    s = NAME_MAX2
    while s >= NAME_MIN2:
        best = None
        for i, pen in cands:
            a, b = name[:i].rstrip(), name[i:].lstrip()
            wa, wb = wn(a, s), wn(b, s)
            if wa <= w1 and wb <= TW:
                cost = max(wa, wb) + pen * 40 + (60 if len(b) < 4 else 0)
                if best is None or cost < best[0]:
                    best = (cost, [a, b])
        if best:
            return s, best[1]
        s -= 0.5
    # no usable break (or still too long): hard split, ellipsis on line two
    s = NAME_HARD
    k = len(name)
    while k > 1 and wn(name[:k], s) > w1:
        k -= 1
    return s, [name[:k], _ellipsize(name[k:], NAME_FACE, s, s * NAME_LS_EM, TW)]


# ---------------------------------------------------------------------------
# Icons (the fonts have no star or fork glyphs)
# ---------------------------------------------------------------------------
def _star(x: float, y: float, r: float = 5.4, color: str = TEXT_3) -> str:
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{n(x + rr * math.cos(a))} {n(y + rr * math.sin(a))}")
    return (f'<path d="M{"L".join(pts)}Z" stroke="{color}" stroke-width="1.15" stroke-linejoin="round" '
            f'fill="none"/>')


def _fork(x: float, y: float, color: str = TEXT_3) -> str:
    a, t, b = 3.4, y - 4.2, y + 4.4
    return (
        f'<circle cx="{n(x - a)}" cy="{n(t)}" r="1.5" stroke="{color}" stroke-width="1.1"/>'
        f'<circle cx="{n(x + a)}" cy="{n(t)}" r="1.5" stroke="{color}" stroke-width="1.1"/>'
        f'<circle cx="{n(x)}" cy="{n(b)}" r="1.5" stroke="{color}" stroke-width="1.1"/>'
        f'<path d="M{n(x - a)} {n(t + 1.5)}V{n(y - .6)}Q{n(x - a)} {n(y + .6)} {n(x - a + 1.2)} {n(y + .6)}'
        f'H{n(x + a - 1.2)}Q{n(x + a)} {n(y + .6)} {n(x + a)} {n(y - .6)}V{n(t + 1.5)}'
        f'M{n(x)} {n(y + .6)}V{n(b - 1.5)}" stroke="{color}" stroke-width="1.1" fill="none" '
        f'stroke-linecap="round"/>'
    )


def _badge(cx: float, cy: float) -> str:
    """Round 'open' badge with a drawn ember north-east arrow (same as the work cards)."""
    a = 4.2
    return (
        f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{BADGE_R}" fill="{BG_2}" stroke="{LINE_1}"/>'
        f'<path d="M{n(cx - a)} {n(cy + a)}L{n(cx + a)} {n(cy - a)}M{n(cx - a + 1.5)} {n(cy - a)}H{n(cx + a)}'
        f'V{n(cy + a - 1.5)}" stroke="{EMBER}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# ---------------------------------------------------------------------------
# The signature
# ---------------------------------------------------------------------------
def _wave(seed: int):
    """A smooth 0..1 profile unique to the repo: a few seeded crests plus a fine ripple,
    eased onto the hairline at both ends."""
    rnd = seeded(seed)
    for _ in range(3):  # decorrelate neighbouring seeds
        rnd()
    k = 3 + int(rnd() * 3)
    bumps = [(0.1 + 0.8 * rnd(), 0.05 + 0.12 * rnd(), 0.35 + 0.65 * rnd()) for _ in range(k)]
    freq, phase, amp = 4 + int(rnd() * 8), rnd(), 0.08 + 0.1 * rnd()

    def raw(u: float) -> float:
        v = sum(a * math.exp(-((u - c) / w) ** 2) for c, w, a in bumps)
        return v + amp * (0.5 + 0.5 * math.sin(2 * math.pi * (freq * u + phase)))

    peak = max(raw(i / 400) for i in range(401)) or 1

    def ease(t: float) -> float:
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    def f(u: float) -> float:
        env = ease(u / 0.13) * ease((1 - u) / 0.13)
        return max(0.0, raw(u) / peak) * env

    return f


def _signature(doc: Doc, p: dict, accent: str, top: float, slot: int, still: bool) -> str:
    """A voiceprint: the repo's waveform mirrored about a centre axis, lit on the
    dot grid, between `top` and the hairline. Mirrored on purpose: a profile
    rising off a baseline reads as an activity chart, and this is not data."""
    bottom = Y_RULE - BAND_FOOT
    room = max(0.0, bottom - top)
    half = min(BAND_MAX, room) / 2
    yc = top + room / 2
    f = _wave(_seed(p))
    out: list[str] = []

    ncols = int((TW - 2) // PITCH) + 1
    gx0 = X0 + (TW - (ncols - 1) * PITCH) / 2
    K = max(0, int((half - 2.5) // PITCH))          # rows each side of the axis

    def amp(x: float) -> float:
        return half * f((x - X0) / TW)

    # soft light behind the loudest column
    ipk = max(range(ncols), key=lambda i: f((gx0 + i * PITCH - X0) / TW))
    gid = doc.uid("sglow")
    doc.defs(
        f'<radialGradient id="{gid}"><stop offset="0" stop-color="{accent}" stop-opacity=".12"/>'
        f'<stop offset=".55" stop-color="{accent}" stop-opacity=".035"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
    )
    gx = min(max(gx0 + ipk * PITCH, X0 + 110), XR - 110)  # keep the light inside the card
    glow = (f'<ellipse cx="{n(gx)}" cy="{n(yc)}" rx="140" '
            f'ry="{n(max(half, 16) * 1.5)}" fill="url(#{gid})"/>')

    grid: dict[int, list[str]] = {k: [] for k in range(K + 1)}
    lit_dots, crest = [], []
    for i in range(ncols):
        x = gx0 + i * PITCH
        a = amp(x)
        m = int((a - PITCH * 0.38) // PITCH) if a >= PITCH * 0.38 else (-1 if a < 1.6 else 0)
        m = min(m, K)
        for k in range(-K, K + 1):
            y = yc + k * PITCH
            if abs(k) > m:
                grid[abs(k)].append(f'<circle cx="{n(x)}" cy="{n(y)}" r=".95"/>')
                continue
            depth = m - abs(k)                     # 0 on the envelope, more towards the axis
            o = 1.0 if depth == 0 else max(0.22, 0.7 - 0.12 * (depth - 1))
            r = 2.05 if depth == 0 else 1.7
            lit_dots.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}"'
                            + (f' fill-opacity="{n(o)}"' if o < 1 else "") + "/>")
        if m > 0:
            crest += [(x, yc - m * PITCH), (x, yc + m * PITCH)]
        elif m == 0:
            crest.append((x, yc))
    for k, dots in grid.items():  # the quiet field fades away from the axis
        if dots:
            o = 0.5 - 0.3 * (k / max(1, K)) ** 1.3
            out.append(f'<g fill="{TEXT_4}" fill-opacity="{n(o)}">{"".join(dots)}</g>')

    # the envelope: top edge, mirrored bottom edge, a soft fill between them
    step = 3.0
    xs = [X0 + i * step for i in range(int(TW // step) + 1)]
    if xs[-1] < XR:
        xs.append(XR)
    upper = [(x, yc - amp(x)) for x in xs]
    lower = [(x, yc + amp(x)) for x in xs]
    d_up = "M" + "L".join(f"{n(x)} {n(y)}" for x, y in upper)
    d_lo = "M" + "L".join(f"{n(x)} {n(y)}" for x, y in lower)
    d_fill = d_up + "L" + "L".join(f"{n(x)} {n(y)}" for x, y in reversed(lower)) + "Z"
    fid, lid = doc.uid("sfill"), doc.uid("sline")
    y0, y1 = n(yc - max(half, 1)), n(yc + max(half, 1))
    doc.defs(
        f'<linearGradient id="{fid}" gradientUnits="userSpaceOnUse" x1="0" y1="{y0}" x2="0" y2="{y1}">'
        f'<stop offset="0" stop-color="{accent}" stop-opacity=".15"/>'
        f'<stop offset=".5" stop-color="{accent}" stop-opacity=".03"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity=".15"/></linearGradient>'
        f'<linearGradient id="{lid}" gradientUnits="userSpaceOnUse" x1="0" y1="{y0}" x2="0" y2="{y1}">'
        f'<stop offset="0" stop-color="{accent}"/>'
        f'<stop offset=".5" stop-color="{accent}" stop-opacity=".18"/>'
        f'<stop offset="1" stop-color="{accent}"/></linearGradient>'
    )
    out.append(
        glow
        + f'<path d="M{n(X0)} {n(yc)}H{n(XR)}" stroke="{accent}" stroke-opacity=".16"/>'
        + f'<path d="{d_fill}" fill="url(#{fid})"/>'
        + f'<g fill="{accent}">{"".join(lit_dots)}</g>'
        + f'<g stroke="url(#{lid})" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="{d_up}"/><path d="{d_lo}"/></g>'
    )
    if still:
        return "".join(out)

    # Ambient (CSS only, so the first frame and reduced motion both show the
    # finished card): a scan line reads the voiceprint, two points ride its
    # edges and the envelope dots glint as it passes. Cards start one after
    # another, so six pins never sweep in lockstep.
    t0 = T_START + ((slot - 1) * T_STAGGER) % T_LOOP
    hi = EMBER_HI if accent == EMBER else "#fff"
    for x, y in crest:
        d = t0 + T_LOOP * T_SCAN * (x - X0) / TW
        out.append(f'<circle class="gl" style="animation-delay:{d:.2f}s" cx="{n(x)}" cy="{n(y)}" r="2.6" '
                   f'fill="{hi}" opacity="0"/>')
    frames = []
    k = 48
    for i in range(k):
        x = X0 + TW * i / k
        frames.append(f"{n(T_SCAN * 100 * i / k)}%{{transform:translate({n(x)}px,{n(yc - amp(x))}px)}}")
    rid = doc.uid("rider")
    doc.defs(
        f'<radialGradient id="{rid}"><stop offset="0" stop-color="{hi}" stop-opacity=".9"/>'
        f'<stop offset=".3" stop-color="{accent}" stop-opacity=".45"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
    )
    rider = (f'<g class="ride" style="animation-delay:{t0:.2f}s">'
             f'<circle r="9" fill="url(#{rid})"/><circle r="2.2" fill="{hi}"/></g>')
    out.append(
        f'<g class="rider" opacity="0" style="animation-delay:{t0:.2f}s">{rider}'
        f'<g transform="translate(0 {n(2 * yc)}) scale(1 -1)">{rider}</g></g>'
    )
    sid = doc.uid("scan")
    doc.defs(
        f'<linearGradient id="{sid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{accent}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{accent}" stop-opacity=".9"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity="0"/></linearGradient>'
    )
    h = 2 * half + 16
    out.append(
        f'<g class="scan" opacity="0" style="animation-delay:{t0:.2f}s">'
        f'<rect x="{n(X0 - 7)}" y="{n(yc - h / 2)}" width="14" height="{n(h)}" fill="url(#{sid})" opacity=".12"/>'
        f'<rect x="{n(X0 - .6)}" y="{n(yc - h / 2)}" width="1.2" height="{n(h)}" fill="url(#{sid})"/></g>'
    )
    sc = n(T_SCAN * 100)
    doc.css(
        f"@keyframes scan{{0%{{opacity:0;transform:translateX(0)}}3%{{opacity:1}}"
        f"{n(T_SCAN * 100 - 3)}%{{opacity:1}}{sc}%,100%{{opacity:0;transform:translateX({n(TW)}px)}}}}",
        f".scan{{animation:scan {n(T_LOOP)}s linear infinite}}",
        "@keyframes gl{0%{opacity:0}2%{opacity:.95}12%,100%{opacity:0}}",
        "@keyframes ride{" + "".join(frames) + f"{sc}%,100%{{transform:translate({n(XR)}px,{n(yc - amp(XR))}px)}}}}",
        f".ride{{animation:ride {n(T_LOOP)}s linear infinite}}",
        f"@keyframes rider{{0%{{opacity:0}}2%{{opacity:1}}{n(T_SCAN * 100 - 2)}%{{opacity:1}}"
        f"{sc}%,100%{{opacity:0}}}}",
        f".rider{{animation:rider {n(T_LOOP)}s linear infinite}}",
        f".gl{{animation:gl {n(T_LOOP)}s ease-out infinite}}",
    )
    return "".join(out)


# ---------------------------------------------------------------------------
# The card
# ---------------------------------------------------------------------------
def _eyebrow(doc: Doc, p: dict, slot: int) -> str:
    out = []
    lead, num = "PINNED · ", f"{slot:02d}"
    out.append(doc.runs(X0, Y_EB, [
        {"text": lead, "face": MONO, "size": LBL, "fill": TEXT_3, "ls": track(LBL, EB_EM)},
        {"text": num, "face": "mono-700", "size": LBL, "fill": TEXT_1, "ls": track(LBL, EB_EM)},
    ]))
    x = X0 + _mono_w(lead) + width(num, "mono-700", LBL, track(LBL, EB_EM)) + track(LBL, EB_EM)

    # status chips at the right edge
    chips = []
    if p.get("archived"):
        chips.append(("Archived", "quiet"))
    if p.get("fork"):
        chips.append(("Fork", "outline"))
    right = XR
    ch_h = 20
    cy_top = Y_EB - _cap(MONO, LBL) / 2 - ch_h / 2
    for label, variant in reversed(chips):
        w = chip_width(label, size=LBL, pad=8, em=0.12)
        svg, _ = chip(doc, right - w, cy_top, label, variant=variant, size=LBL, h=ch_h, pad=8, em=0.12)
        out.append(svg)
        right -= w + 8

    # divider, then the owner/name path (GitHub's casing, lightly tracked)
    x += 10
    out.append(f'<path d="M{n(x + .5)} {n(Y_EB - 9)}V{n(Y_EB + 1)}" stroke="{LINE_1}"/>')
    x += 11
    size, ls = 11, track(11, 0.03)
    room = right - (8 if chips else 0) - x
    owner = p.get("owner") or p["full_name"].split("/")[0]
    sep = "/"
    pre_w = width(owner + sep, MONO, size, ls) + ls
    if pre_w + width("x…", MONO, size, ls) > room:
        owner, sep, pre_w = "", "", 0.0  # no room for the owner: the repo name alone
    name = _ellipsize(p["name"], MONO, size, ls, room - pre_w)
    parts = []
    if owner:
        parts += [
            {"text": owner, "face": MONO, "size": size, "fill": TEXT_3, "ls": ls},
            {"text": sep, "face": MONO, "size": size, "fill": TEXT_4, "ls": ls},
        ]
    parts.append({"text": name, "face": MONO, "size": size, "fill": TEXT_2, "ls": ls})
    out.append(doc.runs(x, Y_EB, parts))
    return "".join(out)


def _meta(doc: Doc, p: dict, accent: str, today: date) -> str:
    """language dot + name · star count · fork count ........ UPDATED 18 DEC 2026"""
    lang = p.get("language")
    stars, forks = _compact(p.get("stars") or 0), _compact(p.get("forks") or 0)
    pushed = p.get("pushed")
    recent = bool(pushed and not p.get("archived") and 0 <= (today - pushed).days <= 7)
    cy = Y_META - _cap(MONO, LBL) / 2

    for em in (0.12, 0.08, 0.04, 0.0):
        ls = track(LBL, em)
        lang_t = (lang or "").upper()
        upd_l, upd_d = "UPDATED ", _date(pushed) if pushed else ""
        right_w = (width(upd_l, MONO, LBL, ls) + ls + width(upd_d, "mono-700", LBL, ls)) if pushed else 0
        if recent:
            right_w += 14
        left_fixed = (14 + 6 + width(stars, MONO, LBL, ls)) + 18 + (12 + 6 + width(forks, MONO, LBL, ls))
        lang_room = TW - right_w - 24 - left_fixed - (18 + 14 if lang else 0)
        if not lang or width(lang_t, MONO, LBL, ls) <= lang_room or em == 0.0:
            break
    out = []
    x = X0
    if lang:
        lang_t = _ellipsize(lang_t, MONO, LBL, ls, lang_room)
        out.append(f'<circle cx="{n(x + 4)}" cy="{n(cy)}" r="4" fill="{accent}"/>')
        out.append(doc.text(x + 14, Y_META, lang_t, face=MONO, size=LBL, fill=TEXT_2, ls=ls))
        x += 14 + width(lang_t, MONO, LBL, ls) + 18
    out.append(_star(x + 5.5, cy - .3))
    out.append(doc.text(x + 14 + 6 - 3, Y_META, stars, face=MONO, size=LBL, fill=TEXT_2, ls=ls))
    x += 14 + 3 + width(stars, MONO, LBL, ls) + 18
    out.append(_fork(x + 4, cy))
    out.append(doc.text(x + 12 + 3, Y_META, forks, face=MONO, size=LBL, fill=TEXT_2, ls=ls))
    if pushed:
        out.append(doc.runs(XR, Y_META, [
            {"text": upd_l, "face": MONO, "size": LBL, "fill": TEXT_3, "ls": ls},
            {"text": upd_d, "face": MONO, "size": LBL, "fill": TEXT_2, "ls": ls},
        ], anchor="end"))
        if recent:
            dx = XR - right_w + 3
            doc.css("@keyframes live{0%,100%{opacity:1}50%{opacity:.25}}", ".live{animation:live 2.4s ease-in-out infinite}")
            out.append(f'<circle class="live" cx="{n(dx)}" cy="{n(cy)}" r="3" fill="{OK}"/>')
    return "".join(out)


def card(p: dict, slot: int, today: date) -> str:
    accent = _accent(p)
    desc = _clean_desc(p.get("description") or "")
    lang = p.get("language")
    bits = [f"Pinned repository {p['full_name']}."]
    if desc:
        bits.append(desc if desc.endswith(".") else desc + ".")
    if lang:
        bits.append(f"Language: {lang}.")
    bits.append(f"{p.get('stars') or 0} stars, {p.get('forks') or 0} forks.")
    if p.get("pushed"):
        bits.append(f"Last pushed {p['pushed'].isoformat()}.")
    if p.get("fork"):
        bits.append("Fork.")
    if p.get("archived"):
        bits.append("Archived.")
    doc = Doc(W, H, f"{p['full_name']} (pinned repository)", " ".join(bits))

    fid = doc.uid("foot")
    doc.defs(
        f'<clipPath id="cardclip"><rect x="{CX}" y="{CY}" width="{CW}" height="{CH}" rx="{R}"/></clipPath>'
        f'<radialGradient id="{fid}" cx=".5" cy="1.12" r=".8">'
        f'<stop offset="0" stop-color="{accent}" stop-opacity=".07"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".55" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
        f'<linearGradient id="edge" gradientUnits="userSpaceOnUse" x1="{CX + R}" y1="0" x2="{CX + CW - R}" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".16"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    )
    out = [
        f'<rect x="{CX}" y="{CY}" width="{CW}" height="{CH}" rx="{R}" fill="{BG_1}"/>',
        f'<rect x="{CX}" y="{CY}" width="{CW}" height="{CH}" rx="{R}" fill="url(#{fid})"/>',
    ]
    out.append(_eyebrow(doc, p, slot))

    size, lines = _name_layout(p["name"])
    lh = size * 1.18
    for i, line in enumerate(lines):
        out.append(doc.text(X0, Y_NAME + i * lh, line, face=NAME_FACE, size=size, fill="url(#silver)",
                            ls=size * NAME_LS_EM))
    out.append(_badge(XR - BADGE_R, Y_NAME - _cap(NAME_FACE, NAME_MAX) / 2))
    y_text = Y_NAME + (len(lines) - 1) * lh  # last baseline so far

    if desc:
        dl = _two_lines(desc, DESC_FACE, DESC_SIZE, TW)
        y0 = y_text + DESC_GAP
        for i, line in enumerate(dl):
            out.append(doc.text(X0, y0 + i * DESC_LH, line, face=DESC_FACE, size=DESC_SIZE, fill=TEXT_2))
        y_text = y0 + (len(dl) - 1) * DESC_LH

    top = y_text + 6 + BAND_GAP  # descenders, then clear space
    out.append(f'<g clip-path="url(#cardclip)">{_signature(doc, p, accent, top, slot, bool(p.get("archived")))}</g>')
    out.append(f'<path d="M{n(X0)} {n(Y_RULE + .5)}H{n(XR)}" stroke="{LINE_1}"/>')
    out.append(_meta(doc, p, accent, today))
    out.append(
        f'<rect x="{CX + .5}" y="{CY + .5}" width="{CW - 1}" height="{CH - 1}" rx="{R - .5}" stroke="{LINE_1}"/>'
        f'<path d="M{CX + R} {CY + 1}H{CX + CW - R}" stroke="url(#edge)"/>'
    )
    doc.add(*out)
    return doc.render()


def render(s: dict) -> dict[str, str]:
    today = s["updated"]
    return {f"pin-{i + 1}.svg": card(p, i + 1, today) for i, p in enumerate((s.get("pins") or [])[:6])}
