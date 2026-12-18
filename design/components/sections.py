"""Section headers (dark + light variants) and the About panel.

Headers mirror the portfolio's centred section titles: a mono eyebrow with an
ember index ("01 / WORK"), the title in Mona Sans 650, an optional subtitle,
and a hairline whose short ember segment and diamond "gate" draw in from the
centre. The hairline carries one bead per README section, centred on the
current one (ember for sections already passed, grey for those to come), so
the seven headers read as a progress rail down the page. They are transparent
so the README can swap them with <picture> by GitHub theme; the light set uses
GitHub's own light-theme greys.

about.svg is a self-contained dark panel: the lead statement, the story with
the one Fraunces accent, a NOW status card and a mono facts strip.
"""

from __future__ import annotations

import fonts
from kit import (
    BG_0, EMBER, EMBER_DEEP, EMBER_HI, FULL_W, GUTTER, LINE_1, LINE_2, OK,
    TEXT_1, TEXT_2, TEXT_3, TEXT_4, Doc, card, n, track, width, wrap,
)

W = FULL_W
CX = W / 2

# ---------------------------------------------------------------------------
# Section headers
# ---------------------------------------------------------------------------
SECTIONS = [
    ("work", "01", "Work", "Selected work", "Six projects and how I built each one."),
    ("about", "02", "About", "About", None),
    ("build", "03", "Build", "How I build", None),
    ("stack", "04", "Stack", "Skills and stack", None),
    ("journey", "05", "Journey", "Experience and achievements", None),
    ("pulse", "06", "Pulse", "GitHub pulse", "Live from the GitHub API, refreshed daily by Actions."),
    ("contact", "07", "Contact", "Contact", None),
]

THEMES = {
    "dark": {
        "title": "url(#silver)",
        "sub": TEXT_3,
        "label": TEXT_3,
        "slash": TEXT_4,
        "num": EMBER,
        "line": "#41444c",
        "seg": EMBER,
        "glint": EMBER_HI,
        "glow": .22,
        "ring": .55,
        "past": EMBER,
        "future": LINE_2,
        "bead": .8,
    },
    "light": {
        "title": "#1f2328",
        "sub": "#59636e",
        "label": "#59636e",
        "slash": "#8c959f",
        "num": "#c2410c",
        "line": "#d0d7de",
        "seg": EMBER_DEEP,
        "glint": EMBER_DEEP,
        "glow": 0,
        "ring": .6,
        "past": EMBER_DEEP,
        "future": "#afb8c1",
        "bead": 1,
    },
}

EY_SIZE = 14
T_SIZE = 36
S_SIZE = 17.5


RAIL_HALF = 330  # hairline half-length
RAIL_SOLID = .22  # gradient offset where the hairline reaches full strength
STEP = 46  # spacing between section stations on the rail


def _fade(dx: float) -> float:
    """Opacity of the hairline gradient at distance dx from the centre."""
    solid = RAIL_HALF * (1 - 2 * RAIL_SOLID)
    return max(0.0, min(1.0, (RAIL_HALF - abs(dx)) / (RAIL_HALF - solid)))


def _stations(index: int, y: float, th: dict) -> str:
    """One bead per README section, laid along the hairline and centred on this
    section: the ones already read sit to the left in the ember accent, the
    ones still to come sit to the right in grey. The rail scrolls from header
    to header, so the set reads as a progress indicator."""
    out = []
    for k in range(len(SECTIONS)):
        d = k - index
        if d == 0:
            continue
        x = CX + d * STEP
        alpha = round(max(.3, _fade(d * STEP)), 2)
        past = d < 0
        color = th["past"] if past else th["future"]
        r = 2.4 if past else 2.6
        t0 = (.35 + .1 * abs(d)) / 1.4
        out.append(
            f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{color}" opacity="{n(alpha * th["bead"])}">'
            f'<animate attributeName="opacity" values="0;0;{n(alpha * th["bead"])}" keyTimes="0;{n(t0)};1" '
            f'dur="{n(1.4 + .25)}s" begin="0s" fill="freeze"/></circle>'
        )
    return "".join(out)


def _rule(doc: Doc, y: float, th: dict, index: int) -> str:
    """Hairline that fades out to both ends, with an ember segment and a
    diamond gate at the centre and a bead per section. SMIL draws it out from
    the centre once; the static attributes are the finished state."""
    half = RAIL_HALF
    seg0, seg1 = 9, 27  # ember segment from/to (distance from centre)
    dur = 1.5
    out = []
    doc.defs(
        f'<linearGradient id="hl" gradientUnits="userSpaceOnUse" x1="{n(CX - half)}" y1="0" x2="{n(CX + half)}" y2="0">'
        f'<stop offset="0" stop-color="{th["line"]}" stop-opacity="0"/>'
        f'<stop offset="{n(RAIL_SOLID)}" stop-color="{th["line"]}"/>'
        f'<stop offset="{n(1 - RAIL_SOLID)}" stop-color="{th["line"]}"/>'
        f'<stop offset="1" stop-color="{th["line"]}" stop-opacity="0"/></linearGradient>'
        f'<radialGradient id="gl"><stop offset="0" stop-color="{th["glint"]}"/>'
        f'<stop offset="1" stop-color="{th["glint"]}" stop-opacity="0"/></radialGradient>'
    )

    def draw(d: str, length: float, stroke: str, sw: float, delay: float, extra: str = "") -> str:
        t0 = delay / dur
        return (
            f'<path d="{d}" stroke="{stroke}" stroke-width="{n(sw)}" stroke-linecap="round" '
            f'stroke-dasharray="{n(length)} {n(length + 2)}" stroke-dashoffset="0"{extra}>'
            f'<animate attributeName="stroke-dashoffset" values="{n(length + 1)};{n(length + 1)};0" '
            f'keyTimes="0;{n(t0)};1" dur="{dur}s" begin="0s" fill="freeze" calcMode="spline" '
            f'keySplines="0 0 1 1;.16 1 .3 1"/></path>'
        )

    # grey hairline: two halves drawn outward from the centre
    for s in (-1, 1):
        out.append(draw(f"M{n(CX + s * seg0)} {n(y)}H{n(CX + s * half)}", half - seg0, "url(#hl)", 1, .25))
    out.append(_stations(index, y, th))
    # ember segment (drawn first, faster)
    if th["glow"]:
        out.append(
            f'<path d="M{n(CX - seg1)} {n(y)}H{n(CX + seg1)}" stroke="{th["seg"]}" stroke-width="7" '
            f'stroke-linecap="round" opacity="{n(th["glow"])}" filter="url(#bl)">'
            f'<animate attributeName="opacity" values="0;{n(th["glow"])}" dur="1s" begin="0s" fill="freeze"/></path>'
        )
        doc.defs('<filter id="bl" x="-30%" y="-400%" width="160%" height="900%"><feGaussianBlur stdDeviation="3.2"/></filter>')
    for s in (-1, 1):
        out.append(draw(f"M{n(CX + s * seg0)} {n(y)}H{n(CX + s * seg1)}", seg1 - seg0, th["seg"], 2, 0))
    # diamond gate, with a thin outline diamond around it (the site's flow-diagram gate)
    r, ro = 4.4, 8.5
    out.append(
        f'<path d="M{n(CX)} {n(y - r)}L{n(CX + r)} {n(y)}L{n(CX)} {n(y + r)}L{n(CX - r)} {n(y)}Z" fill="{th["seg"]}">'
        f'<animate attributeName="opacity" values="0;1" dur=".5s" begin="0s" fill="freeze"/></path>'
        f'<path d="M{n(CX)} {n(y - ro)}L{n(CX + ro)} {n(y)}L{n(CX)} {n(y + ro)}L{n(CX - ro)} {n(y)}Z" '
        f'stroke="{th["seg"]}" stroke-width="1" stroke-opacity="{n(th["ring"])}">'
        f'<animate attributeName="stroke-opacity" values="0;0;{n(th["ring"])}" keyTimes="0;.5;1" dur="1s" begin="0s" fill="freeze"/></path>'
    )
    # ambient: a glint leaves the gate along each half, slowly
    doc.css(
        "@keyframes gl{0%{opacity:0;transform:translateX(0)}12%{opacity:.95}"
        "70%{opacity:0;transform:translateX(var(--tx))}100%{opacity:0;transform:translateX(var(--tx))}}",
        ".gl{opacity:0;animation:gl 7s cubic-bezier(.45,0,.25,1) infinite;animation-delay:var(--o)}",
    )
    for s, o in ((-1, "1.2s"), (1, "4.7s")):
        out.append(
            f'<ellipse class="gl" style="--tx:{s * (half - 60)}px;--o:{o}" cx="{n(CX + s * (seg1 + 4))}" cy="{n(y)}" '
            f'rx="18" ry="1.7" fill="url(#gl)"/>'
        )
    return "".join(out)


def header(num: str, label: str, title: str, sub: str | None, theme: str) -> str:
    th = THEMES[theme]
    _, _, ey_cap = fonts.metrics("mono-400", EY_SIZE)
    _, t_desc, t_cap = fonts.metrics("sans-650", T_SIZE)
    ey = GUTTER + 8 + ey_cap  # eyebrow baseline
    ty = ey + 19 + t_cap  # title baseline
    last = ty
    sy = None
    if sub:
        sy = ty + 31
        last = sy
    ry = last + (22 if sub else 25)
    h = round(ry + 8 + GUTTER)

    doc = Doc(
        W, h,
        f"{num} / {title}",
        f"Section {int(num)} of {len(SECTIONS)}: {title}." + (f" {sub}" if sub else ""),
    )
    if theme == "dark":
        doc.defs(
            '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#e9ebef"/><stop offset=".6" stop-color="#c3c6cd"/>'
            '<stop offset="1" stop-color="#a7abb3"/></linearGradient>'
        )
    ls = track(EY_SIZE, 0.16)
    # letter-spacing trails the last glyph; nudge right by half of it to centre optically
    doc.add(
        doc.runs(CX + ls / 2, ey, [
            {"text": num, "face": "mono-700", "size": EY_SIZE, "fill": th["num"], "ls": ls},
            {"text": " / ", "face": "mono-400", "size": EY_SIZE, "fill": th["slash"], "ls": ls},
            {"text": label.upper(), "face": "mono-400", "size": EY_SIZE, "fill": th["label"], "ls": ls},
        ], anchor="middle"),
        doc.text(CX, ty, title, face="sans-650", size=T_SIZE, fill=th["title"], ls=-0.35, anchor="middle"),
    )
    if sub:
        doc.add(doc.text(CX, sy, sub, face="sans-400", size=S_SIZE, fill=th["sub"], anchor="middle"))
    doc.add(_rule(doc, ry, th, int(num) - 1))
    return doc.render()


# ---------------------------------------------------------------------------
# About panel
# ---------------------------------------------------------------------------
PAD = 40
X0 = GUTTER + PAD  # content left edge
X1 = W - GUTTER - PAD  # content right edge

LEAD = ["I build things people rely on,", "and I keep improving them after launch."]
P1 = (
    "I’m Yuvraj, a full-stack and AI engineer in Delhi. I love the building itself: "
    "the spec, the first time it all runs, the moment the tests go green."
)
ACCENT_PRE = "But "
ACCENT = "I only call it done when I can show it works."
P2 = "That’s why each case study lays out the rules, the checks and the limits, not just the results."

NOW = [
    "Final year at MAIT",
    "Payoneer’s Workforce Management team",
    "Two builds on the go:",
]
BUILDS = ["the portfolio site", "a payments explainer"]

FACTS = [
    ("Base", "Delhi, India"),
    ("Study", "B.Tech CSE-AI, MAIT, 2023-2027"),
    ("CGPA", "8.95/10"),
    ("Open to", "full-time, internships, freelance"),
]


LEAD_SIZE, LEAD_LH = 34, 44
LEAD_TONE2 = TEXT_3
BODY, BODY_LH = 17, 27
A_FACE, A_SIZE = "serif-italic", 22
NOW_LABEL = 11.5
NOW_SIZE, NOW_LH = 16, 22


def _balanced(text: str, face: str, size: float, max_w: float) -> list[str]:
    """wrap(), then shrink the measure while the line count holds, so a
    two-line item breaks evenly instead of leaving a one-word orphan."""
    lines = wrap(text, face, size, max_w)
    if len(lines) < 2:
        return lines
    lo, hi = max_w * .4, max_w
    while hi - lo > 1:
        mid = (lo + hi) / 2
        if len(wrap(text, face, size, mid)) == len(lines):
            hi = mid
        else:
            lo = mid
    return wrap(text, face, size, hi)


def _backdrop(doc: Doc, h: float) -> str:
    pitch = 18
    doc.defs(
        f'<pattern id="grid" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".95" fill="{TEXT_4}" fill-opacity=".5"/></pattern>'
        '<radialGradient id="fade" cx=".3" cy=".3" r=".9">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        '<stop offset=".6" stop-color="#fff" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{n(h)}" fill="url(#fade)"/></mask>'
        f'<radialGradient id="warm" cx=".12" cy="-.05" r=".7">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".13"/>'
        f'<stop offset=".5" stop-color="#7a3d12" stop-opacity=".05"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="warm2" cx=".92" cy="1.1" r=".55">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".08"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2.2"/></filter>'
    )
    doc.css(
        "@keyframes drift{0%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}100%{transform:translate(0,0)}}",
        "@keyframes flick{0%,100%{opacity:.35}50%{opacity:1}}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d)/3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
    )
    out = [
        f'<rect width="{W}" height="{n(h)}" fill="url(#warm)"/>',
        f'<rect width="{W}" height="{n(h)}" fill="url(#warm2)"/>',
        f'<rect width="{W}" height="{n(h)}" fill="url(#grid)" mask="url(#fieldmask)"/>',
    ]
    for x, y, r, dx, dy, d, o in [
        (668, 58, 4.5, -14, 10, 21, -3), (588, 40, 3, 10, 8, 24, -14),
    ]:
        out.append(
            f'<g class="orb" style="--d:{d}s;--o:{o}s;--dx:{dx}px;--dy:{dy}px">'
            f'<circle cx="{x}" cy="{y}" r="{r * 2.6:.1f}" fill="url(#spark)" opacity=".5" filter="url(#soft)"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .45:.1f}" fill="{EMBER_HI}" opacity=".65"/></g>'
        )
    return "".join(out)


def _lead(doc: Doc, y: float) -> tuple[str, float]:
    size, lh = LEAD_SIZE, LEAD_LH
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#eef0f3"/><stop offset=".6" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#a7abb3"/></linearGradient>'
    )
    # two-tone: the claim in bright silver, the follow-through a step quieter
    fills = ["url(#silver)", LEAD_TONE2]
    out = [
        doc.text(X0, y + i * lh, line, face="sans-650", size=size, fill=fills[min(i, 1)], ls=-size * .015)
        for i, line in enumerate(LEAD)
    ]
    return "".join(out), y + (len(LEAD) - 1) * lh


def _accent_width() -> float:
    return width(ACCENT_PRE, "sans-400", BODY) + width(ACCENT, A_FACE, A_SIZE) + 30


def _story(doc: Doc, y: float, col_w: float, g1: float, g2: float) -> tuple[str, float]:
    """Body copy with the single Fraunces accent line. y = first baseline.
    g1/g2 = baseline gaps above/below the accent line. Returns (svg, last baseline)."""
    out = []
    last = y
    for line in _balanced(P1, "sans-400", BODY, col_w):
        out.append(doc.text(X0, y, line, face="sans-400", size=BODY, fill=TEXT_2))
        last = y
        y += BODY_LH
    # "But I only call it done when I can show it works."
    y = last + g1
    pre_w = width(ACCENT_PRE, "sans-400", BODY)
    out.append(doc.runs(X0, y, [
        {"text": ACCENT_PRE, "face": "sans-400", "size": BODY, "fill": TEXT_2},
        {"text": ACCENT, "face": A_FACE, "size": A_SIZE, "fill": TEXT_1},
    ]))
    # ember underline under "show it works", drawn in once
    ux0 = X0 + pre_w + width("I only call it done when I can ", A_FACE, A_SIZE) - 1
    ux1 = X0 + pre_w + width(ACCENT, A_FACE, A_SIZE) - 5
    length = ux1 - ux0 + 8
    uy = y + 8
    out.append(
        f'<path d="M{n(ux0)} {n(uy + 2)}C{n(ux0 + (ux1 - ux0) * .35)} {n(uy - 1)} {n(ux0 + (ux1 - ux0) * .7)} {n(uy)} {n(ux1)} {n(uy + .5)}" '
        f'stroke="{EMBER}" stroke-width="2" stroke-linecap="round" stroke-dasharray="{n(length)} {n(length + 2)}" '
        f'stroke-dashoffset="0" opacity=".9">'
        f'<animate attributeName="stroke-dashoffset" values="{n(length + 1)};{n(length + 1)};0" keyTimes="0;.45;1" '
        f'dur="2s" begin="0s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1"/></path>'
    )
    # ...then a gate turns green: it has been shown to work (static = green)
    gx = X0 + pre_w + width(ACCENT, A_FACE, A_SIZE) + 17
    gy = y - 6.5
    out.append(
        f'<g><circle cx="{n(gx)}" cy="{n(gy)}" r="9" stroke="{OK}" stroke-width="1.3" fill="{OK}" fill-opacity=".08">'
        f'<animate attributeName="stroke" values="{LINE_2};{LINE_2};{OK}" keyTimes="0;.8;1" dur="2.2s" begin="0s" fill="freeze"/>'
        f'<animate attributeName="fill-opacity" values="0;0;.08" keyTimes="0;.8;1" dur="2.2s" begin="0s" fill="freeze"/>'
        f'</circle>'
        f'<path d="M{n(gx - 3.8)} {n(gy + .2)}L{n(gx - 1)} {n(gy + 3)}L{n(gx + 4)} {n(gy - 2.8)}" stroke="{OK}" '
        f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="13 15" stroke-dashoffset="0">'
        f'<animate attributeName="stroke-dashoffset" values="14;14;0" keyTimes="0;.85;1" dur="2.5s" begin="0s" fill="freeze"/>'
        f'</path></g>'
    )
    y += g2
    for line in _balanced(P2, "sans-400", BODY, col_w):
        out.append(doc.text(X0, y, line, face="sans-400", size=BODY, fill=TEXT_2))
        last = y
        y += BODY_LH
    return "".join(out), last


def _now(doc: Doc, x: float, y: float, w: float, gap: float) -> tuple[str, float, float, float]:
    """NOW status card, (x, y) top-left; `gap` = extra space between items.
    Returns (svg, height, header baseline, last baseline)."""
    pad = 22
    ix = x + pad
    body = []
    hy = y + 33  # header baseline
    doc.css(
        "@keyframes ring{0%{opacity:.7;transform:scale(1)}80%,100%{opacity:0;transform:scale(3.2)}}",
        ".ring{transform-box:fill-box;transform-origin:center;animation:ring 2.4s ease-out infinite;opacity:0}",
        "@keyframes pip{0%,100%{opacity:1}50%{opacity:.45}}",
        ".pip{animation:pip 2.4s ease-in-out infinite}",
        "@keyframes act{0%,100%{opacity:.25}35%{opacity:1}70%{opacity:.25}}",
        ".act{animation:act 1.8s ease-in-out infinite;animation-delay:var(--o)}",
    )
    # faint green wash behind the live pip
    doc.defs(
        f'<radialGradient id="live" cx="0" cy="0" r="1"><stop offset="0" stop-color="{OK}" stop-opacity=".09"/>'
        f'<stop offset="1" stop-color="{OK}" stop-opacity="0"/></radialGradient>'
    )
    _, _, mcap = fonts.metrics("mono-700", NOW_LABEL)
    pcy = hy - mcap / 2
    body.append(f'<rect x="{n(x + 1)}" y="{n(y + 1)}" width="{n(w * .62)}" height="90" rx="13" fill="url(#live)"/>')
    body.append(f'<circle class="ring" cx="{n(ix + 4)}" cy="{n(pcy)}" r="4" fill="{OK}"/>')
    body.append(f'<circle class="pip" cx="{n(ix + 4)}" cy="{n(pcy)}" r="4" fill="{OK}"/>')
    body.append(doc.text(ix + 18, hy, "NOW", face="mono-700", size=NOW_LABEL, fill=OK, ls=track(NOW_LABEL, .18)))
    body.append(f'<path d="M{n(ix)} {n(hy + 17)}H{n(x + w - pad)}" stroke="{LINE_1}"/>')

    size, lh = NOW_SIZE, NOW_LH
    ty = hy + 46 + gap / 2
    tx = ix + 18
    tw = x + w - pad - tx
    _, _, scap = fonts.metrics("sans-400", size)
    for i, item in enumerate(NOW):
        lines = _balanced(item, "sans-400", size, tw)
        body.append(f'<circle cx="{n(ix + 4)}" cy="{n(ty - scap / 2)}" r="3" stroke="{TEXT_3}" stroke-width="1.2"/>')
        for j, line in enumerate(lines):
            body.append(doc.text(tx, ty + j * lh, line, face="sans-400", size=size, fill=TEXT_1))
        ty += (len(lines) - 1) * lh + (lh + 13 + gap if i < len(NOW) - 1 else lh + 7)
    # the two builds, as a small tree with activity dots
    tree_x = ix + 4
    top = ty - lh - 7 + 7
    step = lh + 7
    last = ty
    for k, b in enumerate(BUILDS):
        by = ty + k * step
        mid = by - scap / 2
        body.append(
            f'<path d="M{n(tree_x)} {n(top if k == 0 else by - step - scap / 2)}V{n(mid)}H{n(tx - 6)}" '
            f'stroke="{LINE_2}" stroke-opacity=".7" fill="none"/>'
        )
        body.append(doc.text(tx, by, b, face="sans-400", size=size, fill=TEXT_2))
        dx = x + w - pad - 2
        for d in range(3):
            body.append(
                f'<circle class="act" style="--o:{k * .5 + d * .22:.2f}s" cx="{n(dx - (2 - d) * 9)}" cy="{n(mid)}" '
                f'r="2.1" fill="{EMBER}"/>'
            )
        last = by
    h = last - y + pad + 5
    return card(doc, x, y, w, h) + "".join(body), h, hy, last


def _facts(doc: Doc, y: float) -> tuple[str, float]:
    """Mono facts strip across the bottom. y = hairline. Returns (svg, last baseline)."""
    k_size, v_size = 11, 13
    k_ls, v_ls = track(k_size, .16), .2
    widths = [max(width(k.upper(), "mono-400", k_size, k_ls), width(v, "mono-400", v_size, v_ls)) for k, v in FACTS]
    gap = (X1 - X0 - sum(widths)) / (len(FACTS) - 1)
    out = [f'<path d="M{n(X0)} {n(y)}H{n(X1)}" stroke="{LINE_1}"/>']
    ky, vy = y + 31, y + 56
    x = X0
    for i, ((k, v), w) in enumerate(zip(FACTS, widths)):
        out.append(doc.text(x, ky, k.upper(), face="mono-400", size=k_size, fill=TEXT_3, ls=k_ls))
        out.append(doc.text(x, vy, v, face="mono-400", size=v_size, fill=OK if k == "Open to" else TEXT_1, ls=v_ls))
        if i < len(FACTS) - 1:
            sx = x + w + gap / 2
            out.append(f'<path d="M{n(sx)} {n(ky - 11)}V{n(vy + 5)}" stroke="{LINE_1}"/>')
        x += w + gap
    return "".join(out), vy


def about() -> str:
    col_gap = 44
    col_w = max(_accent_width(), 440)
    card_w = X1 - X0 - col_w - col_gap
    lead_y = GUTTER + 65  # cap top sits 40 below the frame, like the side padding

    def compose(doc: Doc, g: float, extra: float) -> tuple[list[str], float, float, float]:
        parts = []
        lead, lead_last = _lead(doc, lead_y)
        parts.append(lead)
        top = lead_last + 40
        now, now_h, hy, now_last = _now(doc, X1 - card_w, top, card_w, extra)
        story, story_last = _story(doc, hy, col_w, g, g)
        parts += [now, story]
        bottom = max(story_last + 22, top + now_h)
        facts, facts_last = _facts(doc, bottom + 30)
        parts.append(facts)
        return parts, facts_last + 40 + GUTTER, story_last, now_last

    # balance: the story's last baseline lands on the card's last baseline
    # The story stretches by 2 * g (gap above and below the accent line); the
    # card stretches by 2.5 * extra (half above the first item, then between
    # items). Keep g in a comfortable range and give the rest to the card.
    g_lo, g_hi = 44.0, 54.0
    g, extra = g_lo, 0.0
    for _ in range(6):
        _, h, s_last, c_last = compose(Doc(W, 100, "", ""), g, extra)
        diff = c_last - s_last
        if abs(diff) < .1:
            break
        g_new = max(g_lo, min(g_hi, g + diff / 2))
        extra -= (diff - 2 * (g_new - g)) / 2.5
        g = g_new
    _, h, s_last, c_last = compose(Doc(W, 100, "", ""), g, extra)
    assert abs(c_last - s_last) < .5, (c_last, s_last)
    h = round(h)
    doc = Doc(
        W, h,
        "About Yuvraj Sachdeva",
        "I build things people rely on, and I keep improving them after launch. "
        "I'm Yuvraj, a full-stack and AI engineer in Delhi. I love the building itself: the spec, "
        "the first time it all runs, the moment the tests go green. But I only call it done when I can show it works. "
        "That's why each case study lays out the rules, the checks and the limits, not just the results. "
        "Now: final year at MAIT, on Payoneer's Workforce Management team, and two builds on the go: "
        "the portfolio site and a payments explainer. Base: Delhi, India. Study: B.Tech CSE-AI, MAIT, 2023-2027. "
        "CGPA 8.95/10. Open to full-time, internships and freelance.",
    )
    fx, fy, fw, fh = GUTTER, GUTTER, W - 2 * GUTTER, h - 2 * GUTTER
    doc.defs(f'<clipPath id="frame"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="20"/></clipPath>')
    parts, _, _, _ = compose(doc, g, extra)
    doc.add(
        f'<rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">', _backdrop(doc, h), "</g>",
        *parts,
        f'<rect x="{fx + .5}" y="{fy + .5}" width="{fw - 1}" height="{fh - 1}" rx="19.5" stroke="{LINE_1}"/>',
    )
    return doc.render()


def build() -> dict[str, str]:
    out: dict[str, str] = {}
    for slug, num, label, title, sub in SECTIONS:
        out[f"h-{slug}.svg"] = header(num, label, title, sub, "dark")
        out[f"h-{slug}-light.svg"] = header(num, label, title, sub, "light")
    out["about.svg"] = about()
    return out
