"""Section 05: the experience timeline and the achievements grid.

experience.svg   a vertical rail, newest first. The current role's node pulses
                 green with a NOW chip; an ember signal keeps climbing the rail
                 toward the present. Two-column entries like the portfolio:
                 role / org / dates on the left, bullets on the right.
achievements.svg a 2x2 grid of metric tiles in the portfolio's metric-block
                 language (mono label, big silver number, outlined chip).

Motion is ambient only: loops whose every frame shows the complete content
(a ping, a signal travelling a path, a sheen passing along a bar). There are no
intro animations that hide content first, because (a) these panels sit far below
the fold, so a one-shot intro would finish before anyone scrolls to it, and
(b) renderers that freeze an <img> SVG's clock at t=0 - headless Chrome in
design/preview.py does exactly that for CSS and SMIL alike - would show the
intro's empty "before" frame. With animation off (prefers-reduced-motion, or a
client without CSS animation) every moving part rests out of sight or on its node.
"""

from __future__ import annotations

import fonts
from kit import (
    BG_0, BG_1, BG_3, DANGER, EMBER, EMBER_HI, FULL_W, GUTTER, LINE_1, LINE_2, OK,
    TEXT_1, TEXT_2, TEXT_3, TEXT_4,
    Doc, card, chip, chip_width, n, seeded, track, width,
)

W = FULL_W
FX = FY = GUTTER
M = 30                      # content margin inside the panel
X0 = FX + M                 # left content edge
X1 = W - FX - M             # right content edge
RADIUS = 20

LABEL = 11                  # mono eyebrow size
LABEL_EM = 0.16
NB = "\u00a0"               # glue: wrap never breaks here; rendered as a plain space


# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------
def _cap(face: str, size: float) -> float:
    return fonts.metrics(face, size)[2]


def _wrap(text: str, face: str, size: float, max_w: float) -> list[str]:
    """kit.wrap, but only breaks at ordinary spaces so NB-glued phrases stay whole."""
    lines, cur = [], ""
    for w in text.split(" "):
        trial = f"{cur} {w}" if cur else w
        if cur and width(trial.replace(NB, " "), face, size) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return [ln.replace(NB, " ") for ln in lines]


def _nwrap(text: str, face: str, size: float, max_w: float) -> list[str]:
    """Greedy wrap without widows: if the last line is a stub, narrow the measure
    a little at a time until a few more words drop down to keep it company."""
    lines = _wrap(text, face, size, max_w)
    w = max_w
    while len(lines) > 1 and width(lines[-1], face, size) < 0.4 * max_w and w > max_w * 0.6:
        w -= 4
        trial = _wrap(text, face, size, w)
        if len(trial) != len(lines):
            break
        lines = trial
    return lines


def _arrow_ne(x: float, y: float, s: float = 4, color: str = EMBER) -> str:
    """North-east arrow centred on (x, y) drawn as a path (mono has no arrows)."""
    return (
        f'<path d="M{n(x - s)} {n(y + s)}L{n(x + s)} {n(y - s)}M{n(x - s / 2)} {n(y - s)}H{n(x + s)}V{n(y + s / 2)}" '
        f'stroke="{color}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _shell(doc: Doc, h: float, glows: list[tuple[float, float, float, float]]) -> tuple[str, str]:
    """Dark panel background (dot field, warm light) and its hairline border.
    glows: (cx, cy, r, opacity) in objectBoundingBox units. The background group
    is left open so callers can add clipped ambient layers before closing it."""
    fw, fh = W - 2 * FX, h - 2 * FY
    pitch = 18
    doc.defs(
        f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{fw}" height="{n(fh)}" rx="{RADIUS}"/></clipPath>'
        f'<pattern id="grid" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".9" fill="{TEXT_4}" fill-opacity=".45"/></pattern>'
        '<linearGradient id="fadeg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".75"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity=".12"/></linearGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{n(h)}" fill="url(#fadeg)"/></mask>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2"/></filter>'
    )
    out = [f'<rect x="{FX}" y="{FY}" width="{fw}" height="{n(fh)}" rx="{RADIUS}" fill="{BG_0}"/>',
           '<g clip-path="url(#frame)">']
    for i, (cx, cy, r, op) in enumerate(glows):
        gid = f"warm{i}"
        doc.defs(
            f'<radialGradient id="{gid}" cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}">'
            f'<stop offset="0" stop-color="{EMBER}" stop-opacity="{n(op)}"/>'
            f'<stop offset=".45" stop-color="#7a3d12" stop-opacity="{n(op * .4)}"/>'
            f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        )
        out.append(f'<rect width="{W}" height="{n(h)}" fill="url(#{gid})"/>')
    out.append(f'<rect width="{W}" height="{n(h)}" fill="url(#grid)" mask="url(#fieldmask)"/>')
    doc.css(
        "@keyframes drift{0%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}"
        "100%{transform:translate(0,0)}}",
        "@keyframes flick{0%,100%{opacity:.3}50%{opacity:.9}}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d)/3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
    )
    border = (
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{fw - 1}" height="{n(fh - 1)}" rx="{RADIUS - .5}" '
        f'stroke="{LINE_1}"/>'
    )
    return "".join(out), border


def _orbs(seed: int, spots: list[tuple[float, float, float]]) -> str:
    """Out-of-focus ember sparks drifting in the panel margins (as in the hero)."""
    rnd = seeded(seed)
    out = []
    for x, y, r in spots:
        d = 17 + rnd() * 8
        dx, dy = (rnd() - .5) * 30, (rnd() - .5) * 24
        o = -rnd() * d
        out.append(
            f'<g class="orb" style="--d:{d:.1f}s;--o:{o:.2f}s;--dx:{dx:.0f}px;--dy:{dy:.0f}px">'
            f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r * 2.6)}" fill="url(#spark)" opacity=".5" filter="url(#soft)"/>'
            f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r * .45)}" fill="{EMBER_HI}" opacity=".7"/></g>'
        )
    return "".join(out)


def _eyebrow(doc: Doc, x: float, y: float, bold: str, rest: str = "", size: float = LABEL) -> str:
    ls = track(size, LABEL_EM)
    parts = [{"text": bold.upper(), "face": "mono-700", "size": size, "fill": TEXT_1, "ls": ls}]
    if rest:
        parts.append({"text": rest.upper(), "face": "mono-400", "size": size, "fill": TEXT_3, "ls": ls})
    return doc.runs(x, y, parts)


def _header(doc: Doc, y: float, bold: str, rest: str, right: str) -> str:
    """Panel header: bold mono eyebrow on the left, where the image links to on the right."""
    out = [_eyebrow(doc, X0, y, bold, rest)]
    size = LABEL
    ls = track(size, 0.12)
    out.append(doc.text(X1 - 16, y, right.upper(), face="mono-400", size=size, fill=TEXT_3, ls=ls, anchor="end"))
    out.append(_arrow_ne(X1 - 4, y - _cap("mono-400", size) / 2))
    return "".join(out)


def _silver(doc: Doc) -> None:
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".55" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
    )


# ---------------------------------------------------------------------------
# experience.svg
# ---------------------------------------------------------------------------
RAIL_X = X0 + 7
LEFT_X = X0 + 40
LEFT_W = 250
RIGHT_X = 352
RIGHT_W = X1 - RIGHT_X

ROLE = ("sans-650", 19)
ORG = ("sans-400", 15)
BODY = ("sans-400", 15)
BODY_LH = 23
DATE = ("mono-400", 11.5)

EXPERIENCE = [
    {
        "role": "Software",
        "org": "Payoneer Workforce Management",
        "date": "since Jul 2026",
        "now": True,
        "bullets": [
            "Built cryptographic signature verification for incoming payment provider requests, plus "
            "endpoint access checks, diagnostic APIs and a country-to-state mapping tool for data migrations.",
            "Worked with product managers on frontend and backend changes for identity, contracts, help "
            "requests, time tracking and payments; debugged and hotfixed production issues with Grafana "
            "logs and Argo CD.",
            "Revamped time logging for client, employee and contractor views; built a session history and "
            "activity view; migrated 450+ icons to custom SVG and MUI icons; and helped move service code "
            "from Express to NestJS.",
        ],
    },
    {
        "role": "Freelance developer",
        "org": "Self-employed",
        "date": "since Jun 2026",
        "bullets": ["Built a lead-capture website for a study-abroad consultancy."],
        "meta": ("Client", "Live on the client’s domain"),
    },
    {
        "role": "AI Engineer Intern",
        "org": "An ed-tech company serving K-12 schools",
        "date": "Feb – May 2026",
        "bullets": [
            f"Gemini{NB}2.5{NB}Pro lead-generation pipelines: each new CBSE circular becomes "
            f"a compliance pitch or free advisory, emailed as a PDF{NB}brief.",
            f"A Streamlit tool on Gemini{NB}2.5{NB}Flash that drafts job descriptions at several "
            f"seniority levels, plus matching take-home assignments.",
            f"A survey report generator: pandas scoring, Matplotlib charts, a{NB}Gemini{NB}2.5{NB}Flash "
            f"narrative, a PDF printed with headless Playwright.",
        ],
    },
    {
        "role": "B.Tech CSE-AI",
        "org": f"Maharaja Agrasen Institute of{NB}Technology (MAIT), New{NB}Delhi",
        "date": "2023 – 2027",
        "bullets": ["Final year; expected graduation June 2027."],
        "cgpa": 8.95,
    },
]


def _bullets(doc: Doc, x: float, y: float, items: list[str], max_w: float) -> tuple[str, float]:
    """Hollow ember markers like the portfolio's lists. y = first baseline.
    Returns (svg, y of the last baseline)."""
    face, size = BODY
    out = []
    by = y
    mid = _cap(face, size) * 0.36  # marker sits on the x-height centre
    for i, item in enumerate(items):
        if i:
            by += BODY_LH + 7
        out.append(
            f'<circle cx="{n(x + 4)}" cy="{n(by - mid)}" r="2.6" stroke="{EMBER}" stroke-opacity=".85" '
            f'stroke-width="1.2"/>'
        )
        for j, line in enumerate(_nwrap(item, face, size, max_w - 18)):
            if j:
                by += BODY_LH
            out.append(doc.text(x + 18, by, line, face=face, size=size, fill=TEXT_2))
    return "".join(out), by


def _cgpa(doc: Doc, x: float, top: float, score: float) -> tuple[str, float]:
    """CGPA as a mini metric block: mono label, silver number, a ten-cell meter
    (one cell per point, the score's worth of them lit). Returns (svg, height)."""
    out = [doc.text(x, top + 12, "CGPA", face="mono-400", size=LABEL, fill=TEXT_3, ls=track(LABEL, LABEL_EM))]
    num_y = top + 45
    num = f"{score:.2f}"
    nw = width(num, "display-650", 30, -0.3)
    out.append(doc.text(x, num_y, num, face="display-650", size=30, fill="url(#silver)", ls=-0.3))
    out.append(doc.text(x + nw + 4, num_y, "/10", face="sans-400", size=15, fill=TEXT_3))
    mx = x + nw + 4 + width("/10", "sans-400", 15) + 24
    mw = min(230, X1 - mx)
    cells, gap, ch = 10, 3, 6
    cw = (mw - gap * (cells - 1)) / cells
    my = num_y - _cap("display-650", 30) / 2 - ch / 2
    for i in range(cells):
        cx = mx + i * (cw + gap)
        out.append(f'<rect x="{n(cx)}" y="{n(my)}" width="{n(cw)}" height="{ch}" rx="1.5" fill="{BG_3}"/>')
        lit = min(1.0, max(0.0, score - i))
        if lit > 0:
            op = .45 + .55 * (i / (cells - 1))
            out.append(
                f'<rect x="{n(cx)}" y="{n(my)}" width="{n(cw * lit)}" height="{ch}" rx="1.5" fill="{EMBER}" '
                f'fill-opacity="{n(op)}"/>'
            )
    return "".join(out), 49


def _entry(doc: Doc, e: dict, y0: float) -> tuple[str, float, float]:
    """One timeline entry. Returns (svg, bottom y, node centre y)."""
    out = []
    rf, rs = ROLE
    role_y = y0 + 19
    node_y = role_y - _cap(rf, rs) / 2
    out.append(doc.text(LEFT_X, role_y, e["role"], face=rf, size=rs, fill=TEXT_1, ls=-0.2))
    if e.get("now"):
        rw = width(e["role"], rf, rs, -0.2)
        svg, _ = chip(doc, LEFT_X + rw + 12, node_y - 10, "Now", variant="ok", size=10.5, h=20, pad=8)
        out.append(svg)
    of, osz = ORG
    ly = role_y
    for i, line in enumerate(_nwrap(e["org"], of, osz, LEFT_W)):
        ly += 24 if i == 0 else 21
        out.append(doc.text(LEFT_X, ly, line, face=of, size=osz, fill=TEXT_2))
    df, dsz = DATE
    ly += 26
    out.append(doc.text(LEFT_X, ly, e["date"].upper(), face=df, size=dsz, fill=TEXT_3, ls=track(dsz, 0.12)))
    left_bottom = ly + 4

    svg, by = _bullets(doc, RIGHT_X, role_y, e["bullets"], RIGHT_W)
    out.append(svg)
    right_bottom = by + 5
    if e.get("meta"):  # portfolio meta row: outlined chip, then mono status
        tag, status = e["meta"]
        # chip label and status share the left column's date baseline: one mono row
        cy = max(by + 18, ly - 11 - _cap("mono-400", 10.5) / 2)
        svg, cw = chip(doc, RIGHT_X + 18, cy, tag, variant="outline", size=10.5, h=22, pad=9)
        out.append(svg)
        out.append(
            doc.text(RIGHT_X + 18 + cw + 12, cy + 11 + _cap("mono-400", 10.5) / 2, status.upper(),
                     face="mono-400", size=10.5, fill=TEXT_3, ls=track(10.5, 0.12))
        )
        right_bottom = cy + 22
    if e.get("cgpa"):
        # the CGPA figure shares its baseline with the date row on the left
        top = max(by + 22, ly - 45)
        svg, h = _cgpa(doc, RIGHT_X + 18, top, e["cgpa"])
        out.append(svg)
        right_bottom = top + h
    return "".join(out), max(left_bottom, right_bottom), node_y


def _rail(doc: Doc, nodes: list[float]) -> str:
    """The timeline rail: green at the present, warming to ember, cooling to grey,
    with an ember signal that keeps climbing toward NOW."""
    top, bottom = nodes[0] - 44, nodes[-1] + 46
    length = bottom - top
    stops = [
        (top, OK, 0),
        (nodes[0], OK, .9),
        ((nodes[0] + nodes[1]) / 2, EMBER, .7),
        (nodes[2], LINE_2, .9),
        (nodes[-1], LINE_2, .7),
        (bottom, LINE_2, 0),
    ]
    doc.defs(
        f'<linearGradient id="railg" gradientUnits="userSpaceOnUse" x1="0" y1="{n(top)}" x2="0" y2="{n(bottom)}">'
        + "".join(
            f'<stop offset="{n((sy - top) / length)}" stop-color="{c}" stop-opacity="{n(o)}"/>'
            for sy, c, o in stops
        )
        + "</linearGradient>"
        f'<radialGradient id="nowglow"><stop offset="0" stop-color="{OK}" stop-opacity=".16"/>'
        f'<stop offset=".4" stop-color="{OK}" stop-opacity=".05"/>'
        f'<stop offset="1" stop-color="{OK}" stop-opacity="0"/></radialGradient>'
    )
    doc.css(
        "@keyframes ping{0%{opacity:.75;transform:scale(1)}80%,100%{opacity:0;transform:scale(3.2)}}",
        ".ping{transform-box:fill-box;transform-origin:center;"
        "animation:ping 2.6s cubic-bezier(.16,1,.3,1) infinite}",
        f"@keyframes climb{{0%{{transform:translateY(0);opacity:0}}12%{{opacity:1}}82%{{opacity:1}}"
        f"100%{{transform:translateY({n(nodes[0] - nodes[-1])}px);opacity:0}}}}",
        ".sig{opacity:0;animation:climb 7.5s cubic-bezier(.45,0,.25,1) infinite}",
    )
    out = [
        f'<circle cx="{RAIL_X}" cy="{n(nodes[0])}" r="90" fill="url(#nowglow)"/>',
        f'<path d="M{RAIL_X} {n(top)}V{n(bottom)}" stroke="url(#railg)" stroke-width="1.5"/>',
    ]
    for delay in (0, -3.75):
        out.append(
            f'<g class="sig" style="animation-delay:{delay}s">'
            f'<circle cx="{RAIL_X}" cy="{n(nodes[-1])}" r="8" fill="url(#spark)" opacity=".8" filter="url(#soft)"/>'
            f'<circle cx="{RAIL_X}" cy="{n(nodes[-1])}" r="1.8" fill="{EMBER_HI}"/></g>'
        )
    for i, y in enumerate(nodes):
        if i == 0:
            out.append(
                f'<circle class="ping" cx="{RAIL_X}" cy="{n(y)}" r="6" stroke="{OK}" stroke-width="1.2"/>'
                f'<circle cx="{RAIL_X}" cy="{n(y)}" r="9" fill="{OK}" fill-opacity=".12"/>'
                f'<circle cx="{RAIL_X}" cy="{n(y)}" r="5" fill="{OK}"/>'
            )
        else:
            out.append(
                f'<circle cx="{RAIL_X}" cy="{n(y)}" r="5.5" fill="{BG_0}" stroke="{LINE_2}" stroke-width="1.4"/>'
                f'<circle cx="{RAIL_X}" cy="{n(y)}" r="1.8" fill="{TEXT_3}"/>'
            )
    return "".join(out)


def experience() -> str:
    doc = Doc(
        W, 100,  # height is set once the entries are laid out
        "Experience — Yuvraj Sachdeva",
        "Timeline, newest first. Now: Software, Payoneer Workforce Management, since July 2026 "
        "(built cryptographic signature verification for incoming payment provider requests, endpoint access "
        "checks, diagnostic APIs and a country-to-state mapping tool for data migrations; frontend and backend "
        "changes for identity, contracts, help requests, time tracking and payments with product managers; "
        "production hotfixes with Grafana logs and Argo CD; revamped time logging, built a session history and "
        "activity view, migrated 450+ icons to custom SVG and MUI icons, and helped move service code from "
        "Express to NestJS). "
        "Freelance developer, self-employed, since June 2026: a lead-capture website for a study-abroad "
        "consultancy, live on the client's domain. AI Engineer Intern at an ed-tech company serving K-12 "
        "schools, February to May 2026: Gemini 2.5 Pro lead-generation pipelines, a Streamlit job-description "
        "tool on Gemini 2.5 Flash and a survey report generator. B.Tech CSE-AI at Maharaja Agrasen Institute "
        "of Technology (MAIT), New Delhi, 2023 to 2027: final year, CGPA 8.95 out of 10, expected "
        "graduation June 2027.",
    )
    _silver(doc)
    head_y, rule_y = 50, 74
    y = rule_y + 34
    entries, nodes, seps = [], [], []
    for i, e in enumerate(EXPERIENCE):
        svg, bottom, node_y = _entry(doc, e, y)
        entries.append(svg)
        nodes.append(node_y)
        if i < len(EXPERIENCE) - 1:
            sep = bottom + 24
            seps.append(sep)
            y = sep + 30
        else:
            y = bottom
    H = round(y + 36 + FY)
    doc.h = H

    bg, border = _shell(doc, H, [(0.04, 0.0, 0.55, 0.14), (1.0, 1.0, 0.6, 0.07)])
    out = [bg, _orbs(5, [(845, 120, 4), (858, H - 34, 5), (470, 27, 3)]), "</g>"]
    out.append(_header(doc, head_y, "Experience", "  ·  newest first", "Résumé · PDF, 141 KB"))
    out.append(f'<path d="M{X0} {rule_y}H{X1}" stroke="{LINE_1}"/>')
    for s in seps:
        out.append(f'<path d="M{LEFT_X} {n(s)}H{X1}" stroke="{LINE_1}"/>')
    out.append(_rail(doc, nodes))
    out.extend(entries)
    doc.add(*out, border)
    return doc.render()


# ---------------------------------------------------------------------------
# achievements.svg
# ---------------------------------------------------------------------------
GAP = 14
TILE_W = (X1 - X0 - GAP) / 2
TILE_H = 268
PAD = 24
IW = TILE_W - 2 * PAD       # tile inner width
BIG = ("display-650", 52)
BIG_LS = -0.5
CAP_Y = TILE_H - 24         # caption baseline, shared by every tile


def _tile_head(doc: Doc, x: float, y: float, name: str, tag: str, variant: str = "outline") -> str:
    out = [_eyebrow(doc, x + PAD, y + 38, name)]
    cw = chip_width(tag)
    top = y + 38 - _cap("mono-700", LABEL) / 2 - 11 + 0.5
    svg, _ = chip(doc, x + TILE_W - PAD - cw, top, tag, variant=variant)
    out.append(svg)
    return "".join(out)


def _label(doc: Doc, x: float, y: float, text: str) -> str:
    return doc.text(x, y, text.upper(), face="mono-400", size=LABEL, fill=TEXT_3, ls=track(LABEL, LABEL_EM))


def _metric(doc: Doc, x: float, y: float, value: str, lead: str, sub: str) -> str:
    """Big silver number with two short lines beside it (bold lead, quiet sub)."""
    face, size = BIG
    out = [
        doc.text(x, y, value, face=face, size=size, fill="url(#silver)", ls=BIG_LS),
        # the hero's light pass, re-used: one diagonal band crosses every number in turn
        doc.text(x, y, value, face=face, size=size, fill="url(#shine)", ls=BIG_LS),
    ]
    sx = x + width(value, face, size, BIG_LS) + 18
    out.append(doc.text(sx, y - 25, lead, face="sans-650", size=16, fill=TEXT_1, ls=-0.1))
    out.append(doc.text(sx, y - 4, sub, face="sans-400", size=14.5, fill=TEXT_2))
    return "".join(out)


def _caption(doc: Doc, x: float, y: float, text: str) -> str:
    return doc.text(x, y, text.upper(), face="mono-400", size=10.5, fill=TEXT_3, ls=track(10.5, 0.12))


def _sheen_css(doc: Doc) -> None:
    doc.defs(
        '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".6"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    )
    doc.css(
        "@keyframes sweep{0%{transform:translateX(0)}24%,100%{transform:translateX(var(--dx))}}",
        ".sweep{animation:sweep var(--p) cubic-bezier(.65,0,.35,1) infinite;animation-delay:var(--o)}",
    )


def _sheen(doc: Doc, shapes: str, x: float, y: float, w: float, h: float, period: float, offset: float) -> str:
    """A light band that passes along `shapes` (clipped to them) once per period.
    At rest it waits just left of the shapes, so a frozen frame shows nothing."""
    cid = doc.uid("sheenclip")
    doc.defs(f'<clipPath id="{cid}">{shapes}</clipPath>')
    band = 56
    return (
        f'<g clip-path="url(#{cid})"><rect class="sweep" style="--p:{period}s;--o:{offset}s;--dx:{n(w + band)}px" '
        f'x="{n(x - band)}" y="{n(y)}" width="{band}" height="{n(h)}" fill="url(#sheen)" opacity=".55"/></g>'
    )


def _leetcode(doc: Doc, x: float, y: float) -> str:
    cx = x + PAD
    out = [card(doc, x, y, TILE_W, TILE_H), _tile_head(doc, x, y, "LeetCode", "Knight", "ember")]
    out.append(_label(doc, cx, y + 76, "Contest rating"))
    out.append(_metric(doc, cx, y + 132, "1,862", "Top 6.09%", "35 contests"))

    # 854 solved, stacked by difficulty
    bar_y, bar_h = y + 186, 8
    parts = [("Easy", 362, OK), ("Medium", 465, EMBER), ("Hard", 27, DANGER)]
    total = sum(v for _, v, _ in parts)
    gap = 3
    avail = IW - gap * (len(parts) - 1)
    out.append(doc.runs(cx, bar_y - 12, [
        {"text": f"{total:,}", "face": "sans-650", "size": 15, "fill": TEXT_1},
        {"text": " solved", "face": "sans-400", "size": 14.5, "fill": TEXT_2},
    ]))
    bx = cx
    shapes = []
    for i, (name, v, c) in enumerate(parts):
        w = avail * v / total
        rect = f'<rect x="{n(bx)}" y="{n(bar_y)}" width="{n(w)}" height="{bar_h}" rx="2"/>'
        shapes.append(rect)
        out.append(rect.replace("/>", f' fill="{c}" fill-opacity=".85"/>'))
        lx, anchor = (bx, "start") if i < 2 else (cx + IW, "end")
        out.append(doc.runs(lx, bar_y + 28, [
            {"text": name.upper() + " ", "face": "mono-400", "size": 10.5, "fill": TEXT_3, "ls": track(10.5, .12)},
            {"text": str(v), "face": "mono-700", "size": 10.5, "fill": c, "ls": track(10.5, .06)},
        ], anchor=anchor))
        bx += w + gap
    out.append(_sheen(doc, "".join(shapes), cx, bar_y, IW, bar_h, 8, 6.5))  # just after the glint
    out.append(_caption(doc, cx, y + CAP_Y, "Snapshot 25 Nov 2026"))
    return "".join(out)


def _ml(doc: Doc, x: float, y: float) -> str:
    cx = x + PAD
    out = [card(doc, x, y, TILE_W, TILE_H), _tile_head(doc, x, y, "ML Challenge 2026", "Measured")]
    out.append(_label(doc, cx, y + 76, "Public-leaderboard macro F0.5"))
    out.append(_metric(doc, cx, y + 132, "0.9825", "Team lead", "team of four"))

    # tiny line: 0.9217 -> 0.9825. Two measured points and nothing in between,
    # so it is drawn as a straight segment, not a fabricated curve.
    lbl = ("mono-400", 10.5)
    ly0, ly1 = y + 210, y + 170
    lx0 = cx + width("0.9217", *lbl, 0.6) + 12
    lx1 = cx + IW - width("0.9825", "mono-700", 10.5, 0.6) - 12
    doc.defs(
        f'<linearGradient id="mlg" gradientUnits="userSpaceOnUse" x1="{n(lx0)}" y1="0" x2="{n(lx1)}" y2="0">'
        f'<stop offset="0" stop-color="{TEXT_3}"/><stop offset="1" stop-color="{EMBER}"/></linearGradient>'
    )
    out.append(f'<path d="M{n(lx0)} {n(ly0)}H{n(lx1)}M{n(lx0)} {n(ly1)}H{n(lx1)}" stroke="{LINE_1}" '
               f'stroke-dasharray="2 4"/>')
    out.append(f'<path d="M{n(lx0)} {n(ly0)}L{n(lx1)} {n(ly1)}" stroke="url(#mlg)" stroke-width="2" '
               f'stroke-linecap="round"/>')
    out.append(f'<circle cx="{n(lx0)}" cy="{n(ly0)}" r="3.5" fill="{BG_1}" stroke="{TEXT_3}" stroke-width="1.4"/>')
    # a signal runs from the first score to the final one; the end node rings when it lands
    period, land = 6.5, 40  # seconds, % of the period at which the signal arrives
    dx, dy = n(lx1 - lx0), n(ly1 - ly0)
    doc.css(
        f"@keyframes run{{0%{{transform:translate(0,0);opacity:0}}6%{{opacity:1}}"
        f"{land}%{{transform:translate({dx}px,{dy}px);opacity:1}}"
        f"{land + 4}%,100%{{transform:translate({dx}px,{dy}px);opacity:0}}}}",
        f".run{{opacity:0;animation:run {period}s cubic-bezier(.45,0,.25,1) infinite}}",
        f"@keyframes land{{0%,{land - 1}%{{opacity:0;transform:scale(1)}}{land}%{{opacity:.85;transform:scale(1)}}"
        f"{land + 30}%,100%{{opacity:0;transform:scale(3.4)}}}}",
        f".land{{opacity:0;transform-box:fill-box;transform-origin:center;"
        f"animation:land {period}s ease-out infinite}}",
    )
    out.append(
        f'<g class="run"><circle cx="{n(lx0)}" cy="{n(ly0)}" r="8" fill="url(#spark)" opacity=".85" '
        f'filter="url(#soft)"/><circle cx="{n(lx0)}" cy="{n(ly0)}" r="2" fill="{EMBER_HI}"/></g>'
    )
    out.append(f'<circle class="land" cx="{n(lx1)}" cy="{n(ly1)}" r="4" stroke="{EMBER}" stroke-width="1.1"/>')
    out.append(f'<circle cx="{n(lx1)}" cy="{n(ly1)}" r="4" fill="{EMBER}"/>')
    c = _cap(*lbl)
    out.append(doc.text(cx, ly0 + c / 2, "0.9217", face=lbl[0], size=lbl[1], fill=TEXT_3, ls=0.6))
    out.append(doc.text(cx + IW, ly1 + c / 2, "0.9825", face="mono-700", size=10.5, fill=EMBER, ls=0.6,
                        anchor="end"))
    out.append(_caption(doc, cx, y + CAP_Y, "1.73M records · 3 countries · Sep 2026"))
    return "".join(out)


def _hackathons(doc: Doc, x: float, y: float) -> str:
    cx = x + PAD
    out = [card(doc, x, y, TILE_W, TILE_H), _tile_head(doc, x, y, "Hackathons", "Participation")]
    items = [
        ("01", "Amazon HackOn 2026", "Entry"),
        ("02", "Smart India Hackathon 2025", "Team · Arogya Sahayak"),
    ]
    top, ph, pg = y + 62, 66, 12
    for i, (idx, title, sub) in enumerate(items):
        py = top + i * (ph + pg)
        out.append(
            f'<rect x="{n(cx + .5)}" y="{n(py + .5)}" width="{n(IW - 1)}" height="{ph - 1}" rx="12" '
            f'fill="{BG_0}" stroke="{LINE_1}"/>'
        )
        out.append(doc.text(cx + 18, py + 30, idx, face="mono-700", size=11, fill=EMBER, ls=0.8))
        tx = cx + 50
        out.append(doc.text(tx, py + 30, title, face="sans-650", size=16, fill=TEXT_1, ls=-0.1))
        out.append(doc.text(tx, py + 50, sub.upper(), face="mono-400", size=10.5, fill=TEXT_3,
                            ls=track(10.5, 0.12)))
    out.append(_caption(doc, cx, y + CAP_Y, "Sep 2025 – Jun 2026"))
    return "".join(out)


def _java(doc: Doc, x: float, y: float) -> str:
    cx = x + PAD
    out = [card(doc, x, y, TILE_W, TILE_H), _tile_head(doc, x, y, "Java practice", "Self-study")]
    out.append(_label(doc, cx, y + 76, "Practice files"))
    out.append(_metric(doc, cx, y + 132, "1,033", "429", "commits"))

    # a month ruler, Jan 2024 to Dec 2025; the practice span runs along it from a
    # hollow start node to an ember end node, the same grammar as the ML line.
    # Rows line up with the LeetCode tile: month marks on the "854 solved" baseline,
    # the ruler on the bar, the years on the EASY / MEDIUM / HARD baseline.
    ry = y + 190
    months = 24
    step = IW / months
    out.append(f'<path d="M{n(cx)} {n(ry)}H{n(cx + IW)}" stroke="{LINE_1}"/>')
    ticks = "".join(f"M{n(cx + m * step)} {n(ry + 3)}v{8 if m % 12 == 0 else 3}" for m in range(months + 1))
    out.append(f'<path d="{ticks}" stroke="{LINE_2}" stroke-opacity=".7"/>')
    # calendar axis: ticks mark the year boundaries, each year is named under the
    # middle of its own span (a label on the Jan 2026 tick would sit right under
    # the NOV node and read as "Nov 2026")
    for m, yr in ((6, "2024"), (18, "2025")):
        out.append(doc.text(cx + m * step, y + 214, yr, face="mono-400", size=10.5, fill=TEXT_3, ls=0.6,
                            anchor="middle"))
    a, b = 7, 23  # start of Aug 2024 .. end of Nov 2025
    sx, sw, sh = cx + a * step, (b - a) * step, 4
    sy = ry - sh / 2
    doc.defs(
        f'<linearGradient id="span" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{TEXT_3}" stop-opacity=".8"/><stop offset="1" stop-color="{EMBER}"/>'
        f"</linearGradient>"
    )
    rect = f'<rect x="{n(sx)}" y="{n(sy)}" width="{n(sw)}" height="{sh}" rx="2"/>'
    out.append(rect.replace("/>", ' fill="url(#span)"/>'))
    out.append(_sheen(doc, rect, sx, sy, sw, sh, 8, 7.2))
    out.append(f'<circle cx="{n(sx)}" cy="{n(ry)}" r="3.5" fill="{BG_1}" stroke="{TEXT_3}" stroke-width="1.4"/>')
    out.append(f'<circle cx="{n(sx + sw)}" cy="{n(ry)}" r="4" fill="{EMBER}"/>')
    # month marks over the two nodes (the year is read off the ruler below)
    out.append(doc.text(sx, y + 174, "AUG", face="mono-400", size=10.5, fill=TEXT_3, ls=track(10.5, .12),
                        anchor="middle"))
    out.append(doc.text(sx + sw, y + 174, "NOV", face="mono-700", size=10.5, fill=EMBER, ls=track(10.5, .12),
                        anchor="middle"))
    out.append(_caption(doc, cx, y + CAP_Y, "Aug 2024 – Nov 2025"))
    return "".join(out)


def achievements() -> str:
    top = 76
    H = round(top + 2 * TILE_H + GAP + M + FY)
    doc = Doc(
        W, H,
        "Achievements — Yuvraj Sachdeva",
        "LeetCode Knight badge: contest rating 1,862, top 6.09%, 35 contests, 854 problems solved "
        "(362 easy, 465 medium, 27 hard), snapshot 25 Nov 2026. ML Challenge 2026: team lead of a team of "
        "four; 0.9825 macro F0.5 on the public leaderboard (measured), up from 0.9217, across 1.73M business "
        "records in three countries. Hackathons, participation: Amazon HackOn 2026 entry and a Smart India "
        "Hackathon 2025 team (Arogya Sahayak), Sep 2025 to Jun 2026. Java practice, self-study: 1,033 "
        "practice files and 429 commits, Aug 2024 to Nov 2025.",
    )
    _silver(doc)
    _sheen_css(doc)
    # Same narrow light band as the hero's name. Its resting position (and so the
    # static / no-SMIL frame) is off the panel to the left, so nothing is hidden
    # or tinted when animation is unavailable.
    doc.defs(
        '<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="-260" y1="0" x2="-60" y2="60">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{EMBER_HI}" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        '<animateTransform attributeName="gradientTransform" type="translate" '
        'values="0 0;0 0;1240 0;1240 0" keyTimes="0;.55;.8;1" dur="8s" begin="1.6s" repeatCount="indefinite"/>'
        "</linearGradient>"
    )
    bg, border = _shell(doc, H, [(0.5, 1.08, 0.7, 0.13), (0.95, -0.05, 0.45, 0.08)])
    out = [bg, _orbs(11, [(450, 66, 3.5), (330, 27, 3), (880, H - 30, 4)]), "</g>"]
    out.append(_header(doc, 50, "Achievements", "  ·  newest first", "LeetCode · yuvii2109"))
    xa, xb = X0, X0 + TILE_W + GAP
    ya, yb = top, top + TILE_H + GAP
    for fn, tx, ty in ((_leetcode, xa, ya), (_ml, xb, ya), (_hackathons, xa, yb), (_java, xb, yb)):
        out.append(fn(doc, tx, ty))
    doc.add(*out, border)
    return doc.render()


def build() -> dict[str, str]:
    return {"experience.svg": experience(), "achievements.svg": achievements()}
