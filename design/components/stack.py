"""Skills and stack panel (assets/stack.svg).

The portfolio lists its stack as seven centred rows of outlined chips. Here the
same seven groups become a bento: Languages runs as a full-width strip, and the
other six sit in two straight columns (the right one a little wider). Every
chip is measured, so each group wraps to exactly three balanced rows and the
grid lines up. As on the site, chips keep their natural width and each row is
centred, under a centred header (hairline, icon tile, NAME · count, hairline).
The daily drivers use the ember chip with a drawn diamond, and a soft ember
glow hops from one to the next in reading order (CSS only; the static frame is
the finished, fully readable state). A faint light sweeps the grid now and then,
and a few embers drift in the margins and gutters, as in the other panels.
"""

from __future__ import annotations

from itertools import combinations

import fonts
from kit import (
    BG_0, EMBER, EMBER_HI, FULL_W, GUTTER, LINE_1, LINE_2, OK, TEXT_1, TEXT_2, TEXT_3, TEXT_4,
    Doc, card, n, seeded, track, width,
)

# ---------------------------------------------------------------------------
# Content (verbatim from the site's "Skills and stack" section)
# ---------------------------------------------------------------------------
GROUPS: list[tuple[str, str, list[str]]] = [
    ("Languages", "code", ["Python", "TypeScript", "JavaScript", "SQL", "Java", "HTML", "CSS"]),
    ("Frontend", "window", [
        "React", "Vite", "Tailwind CSS", "Zod", "Recharts", "shadcn/ui", "React Hook Form",
        "React Router", "Framer Motion", "Next.js",
    ]),
    ("Backend", "server", [
        "Node.js", "FastAPI", "Express", "Pydantic", "Spring Boot", "Kafka", "Temporal", "NestJS",
        "REST APIs", "GraphQL",
    ]),
    ("Databases", "db", [
        "PostgreSQL", "Supabase", "PostgreSQL RLS", "MongoDB", "MySQL", "SQLAlchemy", "Flyway",
        "Redis", "TypeORM",
    ]),
    ("AI/ML", "spark", [
        "pandas", "NumPy", "scikit-learn", "Gemini", "PyTorch", "Hugging Face Transformers",
        "Whisper", "TensorFlow", "LightGBM", "RAG", "LLMs", "Embeddings",
    ]),
    ("Cloud and DevOps", "cloud", [
        "GitHub", "Docker", "GitHub Actions", "Vercel", "Cloudflare", "AWS", "GitLab", "Datadog",
        "Grafana", "Argo CD", "Jira",
    ]),
    ("Testing", "check", [
        "Playwright", "Vitest", "Testing Library", "Jest", "JUnit", "pytest", "Testcontainers",
        "Mockito", "axe-core", "Postman",
    ]),
]
DRIVERS = {
    "Python", "TypeScript", "Java", "React", "Node.js", "FastAPI", "PostgreSQL", "Docker",
    "PyTorch", "LLMs", "Playwright",
}

# ---------------------------------------------------------------------------
# Grid
# ---------------------------------------------------------------------------
W = FULL_W
FX = FY = GUTTER
PAD = 24                      # panel inner padding
X0, X1 = FX + PAD, W - FX - PAD
GAP = 10                      # between cards (same 10 units as two README halves)
CPAD = 16                     # card inner padding

# chips
C_FACE, C_SIZE = "sans-500", 14
C_H, C_PADX, C_GX, C_GY = 28, 10, 6, 7
DIA = 7                       # diamond width inside ember chips
DIA_GAP = 6

# card header
TILE = 28
HEAD_GAP = 14                 # tile bottom -> first chip row
L_FACE, L_SIZE, L_EM = "mono-700", 11.5, 0.14

ALIGN = "center"              # chip rows are centred in their card, like the site's rows
GLOW_STEP = 0.9               # s between ember glows; one lap = 11 chips x 0.9 s


def chip_w(label: str) -> float:
    w = width(label, C_FACE, C_SIZE) + 2 * C_PADX
    return w + (DIA + DIA_GAP if label in DRIVERS else 0)


def flow(labels: list[str], max_w: float) -> list[list[tuple[str, float, float]]]:
    """Greedy wrap -> rows of (label, x offset, width)."""
    rows: list[list[tuple[str, float, float]]] = [[]]
    x = 0.0
    for lab in labels:
        w = chip_w(lab)
        if rows[-1] and x + C_GX + w > max_w:
            rows.append([])
            x = 0.0
        if rows[-1]:
            x += C_GX
        rows[-1].append((lab, x, w))
        x += w
    return rows


def min_width(labels: list[str], n_rows: int) -> float:
    """Smallest chip-area width that wraps `labels` into at most n_rows."""
    lo = max(chip_w(l) for l in labels)
    w = lo
    while len(flow(labels, w)) > n_rows:
        w += 1
    return w


def balanced(labels: list[str], max_w: float, align: str = "center") -> list[list[tuple[str, float, float]]]:
    """Like text-wrap: balance for chips. Keep the greedy row count, but choose
    the break points that make the rows as even as possible (no orphan chip on
    a last row). Chips keep their natural width, as on the site; each row is
    then centred in the card ("center") or set flush left ("left")."""
    ws = [chip_w(l) for l in labels]
    k = len(flow(labels, max_w))
    best, best_cost = None, None
    for cuts in combinations(range(1, len(labels)), k - 1):
        bounds = (0, *cuts, len(labels))
        row_ws = [sum(ws[a:b]) + C_GX * (b - a - 1) for a, b in zip(bounds, bounds[1:])]
        if max(row_ws) > max_w:
            continue
        mean = sum(row_ws) / k
        cost = (round(max(row_ws)), sum((r - mean) ** 2 for r in row_ws))
        if best_cost is None or cost < best_cost:
            best, best_cost = bounds, cost
    rows = []
    for a, b in zip(best, best[1:]):
        row_w = sum(ws[a:b]) + C_GX * (b - a - 1)
        x = (max_w - row_w) / 2 if align == "center" else 0.0
        row = []
        for i in range(a, b):
            row.append((labels[i], x, ws[i]))
            x += ws[i] + C_GX
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
def diamond(cx: float, cy: float, d: float, fill: str, extra: str = "") -> str:
    r = d / 2
    return (
        f'<path d="M{n(cx)} {n(cy - r)}L{n(cx + r)} {n(cy)}L{n(cx)} {n(cy + r)}L{n(cx - r)} {n(cy)}Z" '
        f'fill="{fill}"{extra}/>'
    )


def icon(kind: str, x: float, y: float) -> str:
    """16x16 line icons drawn as paths (no icon font), placed at top-left (x, y)."""
    s = f'stroke="{TEXT_2}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    g = f'<g transform="translate({n(x)} {n(y)})">'
    if kind == "code":
        body = f'<path {s} d="M5 4.5 1.8 8 5 11.5M11 4.5 14.2 8 11 11.5M9.3 3 6.7 13"/>'
    elif kind == "window":
        body = (
            f'<rect {s} x="1.5" y="2.5" width="13" height="11" rx="2"/>'
            f'<path {s} d="M1.5 5.8H14.5M5.6 5.8V13.5"/>'
        )
    elif kind == "server":
        body = (
            f'<rect {s} x="1.8" y="2" width="12.4" height="5.2" rx="1.4"/>'
            f'<rect {s} x="1.8" y="8.8" width="12.4" height="5.2" rx="1.4"/>'
            f'<circle cx="4.7" cy="4.6" r=".9" fill="{EMBER}"/><circle cx="4.7" cy="11.4" r=".9" fill="{TEXT_2}"/>'
        )
    elif kind == "db":
        body = (
            f'<ellipse {s} cx="8" cy="3.8" rx="5.8" ry="2.1"/>'
            f'<path {s} d="M2.2 3.8V12.2C2.2 13.4 4.8 14.3 8 14.3S13.8 13.4 13.8 12.2V3.8'
            f'M2.2 8C2.2 9.2 4.8 10.1 8 10.1S13.8 9.2 13.8 8"/>'
        )
    elif kind == "spark":
        body = (
            f'<path {s} d="M7 2.2C7.5 5.6 8.9 7 12.3 7.5 8.9 8 7.5 9.4 7 12.8 6.5 9.4 5.1 8 1.7 7.5 5.1 7 6.5 5.6 7 2.2Z"/>'
            f'<path d="M12.6 10.6c.2 1.3.7 1.8 2 2-1.3.2-1.8.7-2 2-.2-1.3-.7-1.8-2-2 1.3-.2 1.8-.7 2-2Z" fill="{EMBER}"/>'
        )
    elif kind == "cloud":
        body = (
            f'<path {s} d="M4.6 12.6H11.9A2.9 2.9 0 0 0 12.3 6.8 4.3 4.3 0 0 0 4 6.2 3.2 3.2 0 0 0 4.6 12.6Z"/>'
        )
    else:  # check
        body = (
            f'<circle {s} cx="8" cy="8" r="6.2"/>'
            f'<path d="M5.3 8.2 7.2 10.1 10.8 6.3" stroke="{OK}" stroke-width="1.5" stroke-linecap="round" '
            f'stroke-linejoin="round" fill="none"/>'
        )
    return g + body + "</g>"


class Stack:
    def __init__(self) -> None:
        self.glow_i = 0  # reading-order index of the next ember chip

    # -- chips ------------------------------------------------------------
    def chip(self, doc: Doc, x: float, y: float, label: str, w: float) -> str:
        _, _, cap = fonts.metrics(C_FACE, C_SIZE)
        ty = y + C_H / 2 + cap / 2
        cx0 = x + C_PADX
        if label in DRIVERS:
            i = self.glow_i
            self.glow_i += 1
            cy = y + C_H / 2
            return (
                f'<g style="--o:{i * GLOW_STEP:.2f}s">'
                f'<rect class="halo" x="{n(x - 1)}" y="{n(y - 1)}" width="{n(w + 2)}" height="{n(C_H + 2)}" rx="5" '
                f'fill="none" stroke="{EMBER}" stroke-width="3" filter="url(#bloom)" opacity="0"/>'
                f'<rect class="cf" x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(C_H - 1)}" rx="4" '
                f'fill="{EMBER}" fill-opacity=".09" stroke="{EMBER}" stroke-opacity=".62"/>'
                + diamond(cx0 + DIA / 2, cy, DIA, EMBER, ' class="pip"')
                + doc.text(cx0 + DIA + DIA_GAP, ty, label, face=C_FACE, size=C_SIZE, fill=EMBER)
                + "</g>"
            )
        return (
            f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(C_H - 1)}" rx="4" '
            f'fill="{BG_0}" fill-opacity=".55" stroke="{LINE_2}" stroke-opacity=".5"/>'
            + doc.text(cx0, ty, label, face=C_FACE, size=C_SIZE, fill=TEXT_2)
        )

    def chips(self, doc: Doc, x: float, y: float, labels: list[str], max_w: float, align: str = ALIGN) -> str:
        out = []
        for r, row in enumerate(balanced(labels, max_w, align)):
            for lab, ox, w in row:
                assert -0.01 <= ox and ox + w <= max_w + 0.01, (lab, ox, w, max_w)
                out.append(self.chip(doc, x + ox, y + r * (C_H + C_GY), lab, w))
        return "".join(out)

    # -- card header -------------------------------------------------------
    def label(self, doc: Doc, x: float, cy: float, name: str, count: int) -> tuple[str, float]:
        """Mono 'NAME · 12' centred on cy. Returns (svg, width)."""
        _, _, cap = fonts.metrics(L_FACE, L_SIZE)
        ls = track(L_SIZE, L_EM)
        a = name.upper()
        b = f" · {count}"
        svg = doc.runs(x, cy + cap / 2, [
            {"text": a, "face": L_FACE, "size": L_SIZE, "fill": TEXT_1, "ls": ls},
            {"text": b, "face": "mono-400", "size": L_SIZE, "fill": TEXT_3, "ls": ls},
        ])
        w = width(a, L_FACE, L_SIZE, ls) + ls + width(b, "mono-400", L_SIZE, ls)
        return svg, w

    def tile(self, kind: str, x: float, y: float) -> str:
        return (
            f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{TILE - 1}" height="{TILE - 1}" rx="7" '
            f'fill="{BG_0}" stroke="{LINE_1}"/>'
            + icon(kind, x + (TILE - 16) / 2, y + (TILE - 16) / 2)
        )

    def rule(self, x0: float, x1: float, y: float, fade: str) -> str:
        """1px hairline that fades out towards the card edge ('left'/'right')."""
        gid = "rl" if fade == "left" else "rr"
        return f'<rect x="{n(x0)}" y="{n(y - .5)}" width="{n(x1 - x0)}" height="1" fill="url(#{gid})"/>'

    def group_card(self, doc: Doc, x: float, y: float, w: float, h: float, group) -> str:
        """Card with a centred header (hairline, icon tile, NAME · count, hairline)
        over centred chip rows, the way the site centres each group."""
        name, kind, items = group
        out = [card(doc, x, y, w, h)]
        cy = y + CPAD + TILE / 2
        _, lw = self.label(doc, 0, 0, name, len(items))
        gw = TILE + 11 + lw
        gx = x + (w - gw) / 2
        out.append(self.tile(kind, gx, cy - TILE / 2))
        lab, _ = self.label(doc, gx + TILE + 11, cy, name, len(items))
        out.append(lab)
        l0, l1 = x + CPAD + 4, gx - 14
        r0, r1 = gx + gw + 14, x + w - CPAD - 4
        assert l1 - l0 > 24 and r1 - r0 > 24, f"{name} header label too long for its card"
        out.append(self.rule(l0, l1, cy, "left") + self.rule(r0, r1, cy, "right"))
        out.append(self.chips(doc, x + CPAD, y + CPAD + TILE + HEAD_GAP, items, w - 2 * CPAD))
        return "".join(out)

    def strip(self, doc: Doc, x: float, y: float, w: float, group) -> tuple[str, float]:
        """Full-width single-row card: tile + label on the left, chips on the right."""
        name, kind, items = group
        h = CPAD * 2 + TILE
        out = [card(doc, x, y, w, h)]
        tx, ty = x + CPAD, y + CPAD
        out.append(self.tile(kind, tx, ty))
        lab, lw = self.label(doc, tx + TILE + 11, ty + TILE / 2, name, len(items))
        out.append(lab)
        row_w = sum(chip_w(l) for l in items) + C_GX * (len(items) - 1)
        cx = x + w - CPAD - row_w
        rule_x0 = tx + TILE + 11 + lw + 14
        assert cx - 14 > rule_x0 + 24, "languages strip too tight"
        out.append(self.rule(rule_x0, cx - 14, ty + TILE / 2, "right"))
        out.append(self.chips(doc, cx, ty + (TILE - C_H) / 2, items, row_w + 1, "left"))
        return "".join(out), h


def _header(doc: Doc, y: float) -> str:
    """Mono eyebrow like the other panels: name and totals on the left, the
    legend (a drawn ember diamond) on the right."""
    n_groups = len(GROUPS)
    n_tools = sum(len(g[2]) for g in GROUPS)
    sz = 11
    ls = track(sz, 0.16)
    out = [doc.runs(X0, y, [
        {"text": "STACK", "face": "mono-700", "size": sz, "fill": TEXT_1, "ls": ls},
        {"text": f"  ·  {n_groups} groups  ·  {n_tools} skills".upper(), "face": "mono-400", "size": sz,
         "fill": TEXT_3, "ls": ls},
    ])]
    leg = "DAILY DRIVERS"
    leg_w = width(leg, "mono-400", sz, ls)
    out.append(doc.text(X1, y, leg, face="mono-400", size=sz, fill=TEXT_2, ls=ls, anchor="end"))
    _, _, cap = fonts.metrics("mono-400", sz)
    out.append(diamond(X1 - leg_w - 13, y - cap / 2, 9, EMBER, ' class="legend"'))
    return "".join(out)


def _backdrop(doc: Doc, h: float, orbs: list[tuple[float, float, float]]) -> str:
    """Dot field, warm ambient light and a few drifting embers, as in the hero
    and the other panels. Embers sit in the margins and gutters, so the cards
    pass over them and only their light shows around the edges."""
    pitch = 18
    doc.defs(
        f'<pattern id="sgrid" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".9" fill="{TEXT_4}" fill-opacity=".5"/></pattern>'
        f'<radialGradient id="swarm" cx=".18" cy="1.04" r=".7">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".14"/>'
        f'<stop offset=".5" stop-color="#7a3d12" stop-opacity=".05"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="swarm2" cx=".92" cy="-.05" r=".55">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".1"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2"/></filter>'
        '<filter id="bloom" x="-30%" y="-80%" width="160%" height="260%"><feGaussianBlur stdDeviation="3"/></filter>'
        # card-header hairlines that fade out towards the card edge
        f'<linearGradient id="rl"><stop offset="0" stop-color="{LINE_2}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{LINE_2}" stop-opacity=".55"/></linearGradient>'
        f'<linearGradient id="rr"><stop offset="0" stop-color="{LINE_2}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{LINE_2}" stop-opacity="0"/></linearGradient>'
        # scan light: a soft vertical band of light that sweeps the grid now and then
        '<linearGradient id="sscan" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{EMBER_HI}" stop-opacity=".07"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    )
    doc.css(
        "@keyframes drift{0%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}"
        "100%{transform:translate(0,0)}}",
        "@keyframes flick{0%,100%{opacity:.35}50%{opacity:1}}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d)/3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
    )
    box = f'x="{FX}" y="{FY}" width="{W - 2 * FX}" height="{n(h - 2 * FY)}"'
    out = [
        f'<rect {box} fill="url(#sgrid)" opacity=".7"/>',
        f'<rect {box} fill="url(#swarm)"/>',
        f'<rect {box} fill="url(#swarm2)"/>',
    ]
    rnd = seeded(404)
    for x, y, r in orbs:
        d = 17 + rnd() * 8
        dx, dy = (rnd() - .5) * 24, (rnd() - .5) * 20
        o = -rnd() * d
        out.append(
            f'<g class="orb" style="--d:{d:.1f}s;--o:{o:.2f}s;--dx:{dx:.0f}px;--dy:{dy:.0f}px">'
            f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r * 2.6)}" fill="url(#spark)" opacity=".5" filter="url(#soft)"/>'
            f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r * .45)}" fill="{EMBER_HI}" opacity=".7"/></g>'
        )
    return "".join(out)


def stack() -> str:
    lang, *rest = GROUPS
    # Two straight columns. The right one is wider so that AI/ML (the longest
    # group) still wraps to three chip rows; every card then has three rows,
    # the rows line up across the gutter and the site's order reads row by row:
    # Frontend | Backend, Databases | AI/ML, Cloud and DevOps | Testing.
    left = [g for i, g in enumerate(rest) if i % 2 == 0]
    right = [g for i, g in enumerate(rest) if i % 2 == 1]
    need_l = max(min_width(g[2], 3) for g in left)
    need_r = max(min_width(g[2], 3) for g in right)
    avail = (X1 - X0) - GAP - 4 * CPAD
    slack = avail - need_l - need_r
    assert slack >= 0, f"grid too tight by {-slack}"
    left_w = need_l + slack / 2 + 2 * CPAD
    right_w = (X1 - X0) - GAP - left_w

    row_counts = {len(flow(g[2], left_w - 2 * CPAD)) for g in left} | {
        len(flow(g[2], right_w - 2 * CPAD)) for g in right
    }
    assert row_counts == {3}, f"cards no longer wrap to three rows each: {row_counts}"
    rows_n = 3
    card_h = CPAD + TILE + HEAD_GAP + rows_n * C_H + (rows_n - 1) * C_GY + CPAD

    head_y = FY + 34
    top = FY + 58
    strip_h = CPAD * 2 + TILE
    grid_top = top + strip_h + GAP
    H = grid_top + 3 * card_h + 2 * GAP + PAD + FY

    total = sum(len(g[2]) for g in GROUPS)
    doc = Doc(
        W, H,
        "Skills and stack — Yuvraj Sachdeva",
        f"{total} skills and tools in {len(GROUPS)} groups. "
        + " ".join(f"{g[0]}: {', '.join(g[2])}." for g in GROUPS)
        + " Daily drivers, highlighted in ember: " + ", ".join(
            l for g in GROUPS for l in g[2] if l in DRIVERS) + ".",
    )
    lap = f"{GLOW_STEP * len(DRIVERS):.1f}s"
    doc.css(
        "@keyframes halo{0%,100%{opacity:0}5%{opacity:1}16%{opacity:0}}",
        "@keyframes cf{0%,100%{fill-opacity:.09}5%{fill-opacity:.24}16%{fill-opacity:.09}}",
        "@keyframes pip{0%,100%{fill:" + EMBER + "}5%{fill:#fff3e2}16%{fill:" + EMBER + "}}",
        f".halo{{animation:halo {lap} ease-in-out infinite;animation-delay:var(--o)}}",
        f".cf{{animation:cf {lap} ease-in-out infinite;animation-delay:var(--o)}}",
        f".pip{{animation:pip {lap} ease-in-out infinite;animation-delay:var(--o)}}",
        "@keyframes scan{0%{transform:translateX(0)}55%,100%{transform:translateX(1180px)}}",
        ".scan{animation:scan 11s cubic-bezier(.65,0,.35,1) infinite;animation-delay:1.2s}",
        "@keyframes lg{0%,100%{opacity:1}50%{opacity:.45}}",
        ".legend{animation:lg 3.2s ease-in-out infinite}",
    )
    doc.defs(f'<clipPath id="sframe"><rect x="{FX}" y="{FY}" width="{W - 2 * FX}" height="{n(H - 2 * FY)}" rx="20"/></clipPath>')

    # drifting embers: header band, side margins, two gutter crossings, bottom edge
    gx = X0 + left_w + GAP / 2
    orbs = [
        (330, FY + 16, 3.5), (640, top - 11, 4), (FX + 11, grid_top + card_h * 1.4, 3),
        (W - FX - 11, grid_top + card_h * 2.5, 3.5), (gx, grid_top + card_h + GAP / 2, 3.5),
        (gx, grid_top + 2 * card_h + GAP * 1.5, 2.5), (210, H - FY - 12, 4), (690, H - FY - 10, 3),
    ]

    s = Stack()
    body = [
        f'<rect x="{FX}" y="{FY}" width="{W - 2 * FX}" height="{n(H - 2 * FY)}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#sframe)">', _backdrop(doc, H, orbs), "</g>",
        _header(doc, head_y),
    ]
    svg, _ = s.strip(doc, X0, top, X1 - X0, lang)
    body.append(svg)
    for i, g in enumerate(rest):
        y = grid_top + (i // 2) * (card_h + GAP)
        x, w = (X0, left_w) if i % 2 == 0 else (X1 - right_w, right_w)
        body.append(s.group_card(doc, x, y, w, card_h, g))
    # the occasional scan light, over everything but very faint
    body.append(
        '<g clip-path="url(#sframe)">'
        f'<rect class="scan" x="-260" y="{FY}" width="200" height="{n(H - 2 * FY)}" fill="url(#sscan)"/></g>'
    )
    body.append(
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{W - 2 * FX - 1}" height="{n(H - 2 * FY - 1)}" rx="19.5" '
        f'stroke="{LINE_1}"/>'
    )
    doc.add(*body)
    return doc.render()


def build() -> dict[str, str]:
    return {"stack.svg": stack()}
