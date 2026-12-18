"""How I build: three principles with proof pills, then the five-step pipeline.

Mirrors the portfolio's "Rules first. Model last. Proof always." section:
centred silver title (with the hero's skip-ink ember underline under "always"),
three centred principle columns (each with its PROOF: pills), a "PIPELINE"
hairline divider and the numbered pipeline 01 Spec ... 05 Ship. The field
carries the hero's twinkling ember signals, only in measured empty regions.

Motion (CSS, one 7 s loop): a cyan pulse travels connector to connector,
each box lights as it arrives, four gate ticks turn green one by one at
"Tests and gates", the gate box settles green, and only then does the pulse
reach "Ship", which glows ember for a moment. With animation off (reduced
motion, or a client that ignores CSS) the static attributes show the finished
diagram: every tick green, every connector drawn, nothing mid-flight. Every
overlay (lit borders, pulses, caret, Ship glow, sparks) is also opacity="0" as
an attribute, so a renderer that drops the <style> still shows that state.
"""

from __future__ import annotations

import fonts
from kit import (
    BG_0, BG_1, EMBER, EMBER_HI, FULL_W, GUTTER, HEADING, LINE_1, LINE_2, OK, SIGNAL,
    TEXT_1, TEXT_2, TEXT_3, TEXT_4,
    Doc, n, seeded, track, width, wrap,
)

W = FULL_W
FX = FY = GUTTER
FW = W - 2 * GUTTER
CX = W / 2

# Column grid: 26 | 262 | 26 | 262 | 26 | 262 | 26  == FW (890)
COL_W = 262
COL_GAP = 26
COL_X = [FX + COL_GAP + i * (COL_W + COL_GAP) for i in range(3)]
COL_CX = [x + COL_W / 2 for x in COL_X]
BODY_W = 256

LOOP = 7.0  # seconds
EASE = "cubic-bezier(.16,1,.3,1)"

PRINCIPLES = [
    {
        "eyebrow": "Rules first",
        "glyph": "gate",
        "title": "Rules decide",
        "body": "Code makes the calls that must be right every time: ledger checks, range bars and scores, schedules.",
        "proof": ["Payments that explain themselves", "Diagnostics Summarizer"],
    },
    {
        "eyebrow": "Model last",
        "glyph": "model",
        "title": "The model handles real ambiguity, and gets checked",
        "body": (
            "A model only gets the parts rules cannot settle, and its output is checked "
            "against the source of truth before anyone sees it."
        ),
        "proof": ["Payments that explain themselves", "The daily letter"],
    },
    {
        "eyebrow": "Proof always",
        "glyph": "check",
        "title": "Tests are the contract",
        "body": "A change ships when the tests and budgets pass, not when it looks done.",
        "proof": ["The daily letter"],
    },
]

STEPS = [
    ("01", "Spec", None),
    ("02", "Plan", None),
    ("03", "AI agents build to my spec", "CLAUDE CODE, KIRO"),
    ("04", "Tests and gates", "ticks"),
    ("05", "Ship", None),
]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def balanced(text: str, face: str, size: float, max_w: float, ls: float = 0.0) -> list[str]:
    """Wrap to the fewest lines that fit max_w, then narrow the measure as far
    as possible without adding a line, so the lines come out even (no widows)."""
    lines = wrap(text, face, size, max_w, ls)
    lo, hi, best = max_w * 0.4, max_w, lines
    for _ in range(22):
        mid = (lo + hi) / 2
        trial = wrap(text, face, size, mid, ls)
        if len(trial) <= len(lines) and max(width(t, face, size, ls) for t in trial) <= mid:
            best, hi = trial, mid
        else:
            lo = mid
    return best


def pct(t: float) -> str:
    """Seconds into the loop -> keyframe percentage."""
    return f"{max(0.0, min(100.0, t / LOOP * 100)):.2f}".rstrip("0").rstrip(".") + "%"


def cap(face: str, size: float) -> float:
    return fonts.metrics(face, size)[2]


# ---------------------------------------------------------------------------
# backdrop
# ---------------------------------------------------------------------------
def _field(doc: Doc, h: float, zones: list[tuple[float, float, float, float]]) -> str:
    """Faint dot grid, faded toward the frame, warm ember light, a few slow embers, and the hero's
    twinkling signals, placed on grid dots inside `zones` (x0, y0, x1, y1) so they never sit on type."""
    pitch = 18
    doc.defs(
        f'<pattern id="grid" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".95" fill="{TEXT_4}" fill-opacity=".5"/></pattern>'
        '<radialGradient id="fade" cx=".5" cy=".5" r=".7">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".85"/>'
        '<stop offset=".6" stop-color="#fff" stop-opacity=".5"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{n(h)}" fill="url(#fade)"/></mask>'
        # warm light pooling under the pipeline, plus a faint wash behind the title
        f'<radialGradient id="warm" cx=".5" cy="1.02" r=".7">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".15"/>'
        f'<stop offset=".45" stop-color="#7a3d12" stop-opacity=".07"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="warm2" cx=".14" cy="-.04" r=".55">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".08"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2.2"/></filter>'
    )
    doc.css(
        "@keyframes drift{0%,100%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}}",
        "@keyframes flick{0%,100%{opacity:.35}50%{opacity:1}}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d)/3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
        "@keyframes tw{0%,100%{opacity:0}45%{opacity:0}55%{opacity:1}70%{opacity:.15}}",
        "@keyframes clear{0%,62%{opacity:0;transform:scale(.2)}66%{opacity:1}100%{opacity:0;transform:scale(2.6)}}",
        ".tw{opacity:0;animation:tw var(--d) ease-in-out infinite;animation-delay:var(--o)}",
        ".clr{opacity:0;transform-box:fill-box;transform-origin:center;animation:clear var(--d) ease-out infinite;"
        "animation-delay:var(--o)}",
    )
    out = [
        f'<rect width="{W}" height="{n(h)}" fill="url(#warm)"/>',
        f'<rect width="{W}" height="{n(h)}" fill="url(#warm2)"/>',
        f'<rect width="{W}" height="{n(h)}" fill="url(#grid)" mask="url(#fieldmask)"/>',
    ]
    rnd = seeded(903)
    # out-of-focus embers kept to the margins, away from the type
    for x, y, r, dx, dy, d in [
        (64, 70, 4, 14, 10, 21), (842, 120, 5, -12, 12, 24), (30, 470, 3.5, 12, -10, 19),
        (872, 520, 4, -10, -12, 23), (300, 36, 3, 10, 8, 18),
    ]:
        o = -rnd() * d
        out.append(
            f'<g class="orb" style="--d:{d}s;--o:{o:.2f}s;--dx:{dx}px;--dy:{dy}px">'
            f'<circle cx="{x}" cy="{y}" r="{r * 2.6:.1f}" fill="url(#spark)" opacity=".5" filter="url(#soft)"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .45:.1f}" fill="{EMBER_HI}" opacity=".65"/></g>'
        )
    # twinkling signals on the dot grid, about three per empty zone; one per lower zone "clears" (green ring)
    rnd = seeded(2109)
    for zi, (x0, y0, x1, y1) in enumerate(zones):
        cells = [
            (gx * pitch + pitch / 2, gy * pitch + pitch / 2)
            for gx in range(int(x0 // pitch), int(x1 // pitch) + 1)
            for gy in range(int(y0 // pitch), int(y1 // pitch) + 1)
            if x0 <= gx * pitch + pitch / 2 <= x1 and y0 <= gy * pitch + pitch / 2 <= y1
        ]
        picked: list[tuple[float, float]] = []
        while cells and len(picked) < 3:
            c = cells.pop(int(rnd() * len(cells)))
            if all(abs(c[0] - q[0]) + abs(c[1] - q[1]) > 3 * pitch for q in picked):
                picked.append(c)
        for k, (x, y) in enumerate(picked):
            d = 4 + rnd() * 5
            o = -rnd() * d
            out.append(f'<circle class="tw" style="--d:{d:.2f}s;--o:{o:.2f}s" cx="{n(x)}" cy="{n(y)}" r="1.6" '
                       f'fill="{EMBER}" opacity="0"/>')
            if k == 0 and zi in (2, 3):
                out.append(f'<circle class="clr" style="--d:{d:.2f}s;--o:{o:.2f}s" cx="{n(x)}" cy="{n(y)}" r="4" '
                           f'stroke="{OK}" stroke-width="1" opacity="0"/>')
    return "".join(out)


# ---------------------------------------------------------------------------
# heading block
# ---------------------------------------------------------------------------
def _title(doc: Doc, y: float) -> str:
    """'Rules first. Model last. ' in silver + 'Proof always.' in the Fraunces accent."""
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".6" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#a3a7b0"/></linearGradient>'
    )
    a, b = "Rules first. Model last. ", "Proof always."
    a_face, a_size, a_ls = "sans-650", 33, -0.5
    b_face, b_size = "serif-italic", 37
    aw = width(a, a_face, a_size, a_ls) + a_ls  # browsers add spacing after the last glyph too
    bw = width(b, b_face, b_size)
    x0 = CX - (aw + bw) / 2
    bx = x0 + aw
    # the hero's hand-drawn ember underline, here under "always" (the same signature stroke)
    ux0 = bx + width("Proof ", b_face, b_size) - 1
    ux1 = bx + width("Proof always", b_face, b_size) + 2
    uy = y + 9
    # skip-ink: the stroke breaks around the descender of the "y" instead of crossing it
    doc.defs(
        f'<mask id="skipink" maskUnits="userSpaceOnUse" x="{n(ux0 - 10)}" y="{n(uy - 20)}" '
        f'width="{n(ux1 - ux0 + 20)}" height="40">'
        f'<rect x="{n(ux0 - 10)}" y="{n(uy - 20)}" width="{n(ux1 - ux0 + 20)}" height="40" fill="#fff"/>'
        + doc.text(bx, y, b, face=b_face, size=b_size, fill="#000", attrs='stroke="#000" stroke-width="7" stroke-linejoin="round"')
        + "</mask>"
    )
    underline = (
        f'<path mask="url(#skipink)" d="M{n(ux0)} {n(uy + 2)}C{n(ux0 + (ux1 - ux0) * .35)} {n(uy - 1.5)} '
        f'{n(ux0 + (ux1 - ux0) * .7)} {n(uy - .5)} {n(ux1)} {n(uy)}" '
        f'stroke="{EMBER}" stroke-width="2.2" stroke-linecap="round" opacity=".9"/>'
    )
    return (
        doc.text(x0, y, a, face=a_face, size=a_size, fill="url(#silver)", ls=a_ls, attrs='xml:space="preserve"')
        + doc.text(bx, y, b, face=b_face, size=b_size, fill=EMBER_HI)
        + underline
    )


def _subtitle(doc: Doc, y: float) -> tuple[str, float]:
    lines = ["Wanting it is your part. Getting it right is mine.", "Each principle below comes with its proof."]
    lh = 27
    out = [doc.text(CX, y + i * lh, t, size=17, fill=TEXT_2, anchor="middle") for i, t in enumerate(lines)]
    return "".join(out), y + lh * (len(lines) - 1)


# ---------------------------------------------------------------------------
# principle columns
# ---------------------------------------------------------------------------
def _glyph(kind: str, cx: float, cy: float) -> str:
    if kind == "gate":  # the ember diamond gate from the flow diagrams
        s = 5.6
        return (
            f'<path d="M{n(cx)} {n(cy - s)}L{n(cx + s)} {n(cy)}L{n(cx)} {n(cy + s)}L{n(cx - s)} {n(cy)}Z" '
            f'fill="{EMBER}" fill-opacity=".18" stroke="{EMBER}" stroke-width="1.3" stroke-linejoin="round"/>'
        )
    if kind == "model":  # the dashed MODEL box
        s = 10.5
        return (
            f'<rect x="{n(cx - s / 2)}" y="{n(cy - s / 2)}" width="{s}" height="{s}" rx="2.2" '
            f'stroke="{TEXT_2}" stroke-width="1.2" stroke-dasharray="2.6 2"/>'
            f'<circle cx="{n(cx)}" cy="{n(cy)}" r="1.4" fill="{TEXT_2}"/>'
        )
    # check: passed
    return (
        f'<circle cx="{n(cx)}" cy="{n(cy)}" r="6" stroke="{OK}" stroke-width="1.3" fill="{OK}" fill-opacity=".1"/>'
        f'<path d="M{n(cx - 2.8)} {n(cy + .1)}L{n(cx - .8)} {n(cy + 2.1)}L{n(cx + 3)} {n(cy - 2.2)}" '
        f'stroke="{OK}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _pill(doc: Doc, cx: float, y: float, label: str) -> tuple[str, float]:
    """Rounded link pill: TEXT_1 label + ember arrow. (cx, y) = top centre."""
    size, h, pad, gap = 13.5, 30, 13, 5
    tw = width(label, "sans-400", size)
    aw = width("→", "sans-400", size)
    w = pad + tw + gap + aw + pad
    x = cx - w / 2
    ty = y + h / 2 + cap("sans-400", size) / 2
    svg = (
        f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{h - 1}" rx="{n((h - 1) / 2)}" '
        f'fill="{BG_0}" fill-opacity=".7" stroke="{LINE_2}" stroke-opacity=".85"/>'
        + doc.text(x + pad, ty, label, face="sans-400", size=size, fill=TEXT_1)
        + doc.text(x + pad + tw + gap, ty, "→", face="sans-400", size=size, fill=EMBER)
    )
    return svg, w


def _columns(doc: Doc, top: float) -> tuple[str, list[float]]:
    out = []
    head_size, head_lh = 19, 26
    body_size, body_lh = 15.5, 24
    eyebrow_y = top
    head_y = top + 36
    bottoms = []
    for i, p in enumerate(PRINCIPLES):
        cx = COL_CX[i]
        # eyebrow: glyph + mono label, centred as one unit
        lab = p["eyebrow"].upper()
        lsz = 11
        lw = width(lab, "mono-400", lsz, track(lsz))  # ink width (trailing tracking excluded)
        gw = 14
        ux = cx - (gw + 9 + lw) / 2
        out.append(_glyph(p["glyph"], ux + gw / 2, eyebrow_y - cap("mono-400", lsz) / 2))
        out.append(doc.text(ux + gw + 9, eyebrow_y, lab, face="mono-400", size=lsz, fill=TEXT_3, ls=track(lsz)))

        # heading
        heads = balanced(p["title"], "sans-650", head_size, COL_W, -0.2)
        for k, line in enumerate(heads):
            assert width(line, "sans-650", head_size, -0.2) <= COL_W, line
            out.append(doc.text(cx, head_y + k * head_lh, line, face="sans-650", size=head_size,
                                fill=HEADING, ls=-0.2, anchor="middle"))
        y = head_y + (len(heads) - 1) * head_lh + 32

        # body
        lines = balanced(p["body"], "sans-400", body_size, BODY_W)
        for k, line in enumerate(lines):
            out.append(doc.text(cx, y + k * body_lh, line, size=body_size, fill=TEXT_2, anchor="middle"))
        y += (len(lines) - 1) * body_lh + 34

        # PROOF: + pills
        psz = 10.5
        out.append(doc.text(cx + track(psz) / 2, y, "PROOF:", face="mono-700", size=psz, fill=TEXT_3,
                            ls=track(psz), anchor="middle"))
        y += 13
        for label in p["proof"]:
            svg, w = _pill(doc, cx, y, label)
            assert w <= COL_W, (label, w)
            out.append(svg)
            y += 30 + 9
        bottoms.append(y - 9)
    return "".join(out), bottoms


# ---------------------------------------------------------------------------
# pipeline
# ---------------------------------------------------------------------------
def _pipeline(doc: Doc, top: float) -> tuple[str, float]:
    bh = 92
    pad = 16
    t_face, t_size = "sans-500", 17
    min_w = 84
    widths = [max(min_w, width(t, t_face, t_size, -0.1) + pad * 2 + 2) for _, t, _ in STEPS]
    span_l, span_r = COL_X[0], COL_X[2] + COL_W
    conn = (span_r - span_l - sum(widths)) / (len(STEPS) - 1)
    xs, x = [], span_l
    for w in widths:
        xs.append(x)
        x += w + conn
    mid = top + bh / 2

    # --- timeline (seconds) -------------------------------------------------
    # 0.1 Spec lights . 0.45 pulse . 1.05 Plan . 1.5 pulse . 2.1 agents build . 2.75 pulse
    # 3.35 gates: ticks 3.6-4.35, box settles green . 4.75 pulse . 5.35 Ship glows ember
    # 6.0-6.3 Ship fades . 6.3-6.6 the ticks reset . 6.6-7.0 rest, then the loop starts again
    travel = 0.6
    seg_start = [0.45, 1.5, 2.75, 4.75]  # pulse leaves box i at this time
    arrive = [s + travel for s in seg_start]
    tick_t = [3.6, 3.85, 4.1, 4.35]
    ship_peak = arrive[3] + 0.35

    css = [
        f".pulse{{opacity:0}}",
        f".lit,.okb,.shipglow{{opacity:0}}",
    ]
    out = []

    # boxes
    for i, ((num, title, sub), bx, bw) in enumerate(zip(STEPS, xs, widths)):
        ship = i == len(STEPS) - 1
        out.append(
            f'<rect x="{n(bx + .5)}" y="{n(top + .5)}" width="{n(bw - 1)}" height="{bh - 1}" rx="10" '
            f'fill="{BG_1}" stroke="{LINE_1}"/>'
            f'<path d="M{n(bx + 10)} {n(top + 1)}H{n(bx + bw - 10)}" stroke="url(#edge)"/>'
        )
        # activity overlays (hidden in the static state)
        if ship:
            out.append(
                f'<g class="shipglow" opacity="0">'
                f'<rect x="{n(bx - 14)}" y="{n(top - 14)}" width="{n(bw + 28)}" height="{bh + 28}" rx="22" fill="url(#shiphalo)"/>'
                f'<rect x="{n(bx + .5)}" y="{n(top + .5)}" width="{n(bw - 1)}" height="{bh - 1}" rx="10" '
                f'fill="{EMBER}" fill-opacity=".07" stroke="{EMBER}" stroke-opacity=".85"/></g>'
            )
        else:
            out.append(
                f'<rect class="lit lit{i}" opacity="0" x="{n(bx + .5)}" y="{n(top + .5)}" width="{n(bw - 1)}" height="{bh - 1}" '
                f'rx="10" fill="{SIGNAL}" fill-opacity=".04" stroke="{SIGNAL}" stroke-opacity=".7"/>'
            )
        if sub == "ticks":
            out.append(
                f'<rect class="okb" opacity="0" x="{n(bx + .5)}" y="{n(top + .5)}" width="{n(bw - 1)}" height="{bh - 1}" '
                f'rx="10" fill="{OK}" fill-opacity=".05" stroke="{OK}" stroke-opacity=".75"/>'
            )
        tx = bx + pad
        out.append(doc.text(tx, top + 25, num, face="mono-400", size=11, fill=TEXT_3, ls=track(11, .08)))
        out.append(doc.text(tx, top + 53, title, face=t_face, size=t_size, fill=TEXT_1, ls=-0.1))
        if ship:
            out.append(doc.text(tx, top + 53, title, face=t_face, size=t_size, fill=EMBER_HI, ls=-0.1,
                                cls="shipglow", opacity=0))
        if sub == "ticks":
            r, gap = 6.5, 7
            for k in range(4):
                cx, cy = tx + r + k * (2 * r + gap), top + 72
                # pending ring underneath, passed tick on top (the finished state)
                out.append(
                    f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{r - .5}" stroke="{LINE_2}" stroke-opacity=".8"/>'
                    f'<g class="tick tick{k}">'
                    f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{r - .5}" fill="{OK}" fill-opacity=".14" stroke="{OK}"/>'
                    f'<path d="M{n(cx - 2.9)} {n(cy + .1)}L{n(cx - .9)} {n(cy + 2.1)}L{n(cx + 3)} {n(cy - 2.3)}" '
                    f'stroke="{OK}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></g>'
                )
        elif sub:
            ssz = 10.5
            out.append(doc.text(tx, top + 74, sub, face="mono-400", size=ssz, fill=TEXT_3, ls=track(ssz, .14)))
            # a caret blinks after the agents' names while this step is running
            cx = tx + width(sub, "mono-400", ssz, track(ssz, .14)) + track(ssz, .14) + 2
            out.append(f'<rect class="caret" opacity="0" x="{n(cx)}" y="{n(top + 74 - cap("mono-400", ssz) - 1)}" '
                       f'width="6" height="{n(cap("mono-400", ssz) + 2)}" rx="1" fill="{SIGNAL}"/>')

    # connectors + pulses
    for i in range(len(STEPS) - 1):
        x1 = xs[i] + widths[i] + 5
        x2 = xs[i + 1] - 5
        head = 4.2
        out.append(
            f'<path d="M{n(x1)} {n(mid)}H{n(x2 - head)}" stroke="{SIGNAL}" stroke-opacity=".5" stroke-width="1.4"/>'
            f'<path d="M{n(x2 - head * 1.4)} {n(mid - head)}L{n(x2)} {n(mid)}L{n(x2 - head * 1.4)} {n(mid + head)}Z" '
            f'fill="{SIGNAL}" fill-opacity=".75"/>'
        )
        length = x2 - x1 - head * 1.6
        out.append(
            f'<g class="pulse p{i}" opacity="0" transform="translate({n(x1)} {n(mid)})"><g class="pm{i}">'
            f'<path d="M-16 0H0" stroke="url(#trail)" stroke-width="2.2" stroke-linecap="round"/>'
            f'<circle r="8" fill="url(#pglow)"/>'
            f'<circle r="2.8" fill="#dffaff"/></g></g>'
        )
        a, b = seg_start[i], arrive[i]
        css.append(
            f"@keyframes pm{i}{{0%,{pct(a)}{{transform:translateX(0)}}"
            f"{pct(b)},100%{{transform:translateX({n(length)}px)}}}}"
            f"@keyframes p{i}{{0%,{pct(a - .01)}{{opacity:0}}{pct(a + .08)},{pct(b - .1)}{{opacity:1}}"
            f"{pct(b + .02)},100%{{opacity:0}}}}"
            f".p{i}{{animation:p{i} {LOOP}s linear infinite}}"
            f".pm{i}{{animation:pm{i} {LOOP}s cubic-bezier(.45,0,.55,1) infinite}}"
        )

    # box light-up windows: box 0 at the loop start, then on each arrival
    lit_windows = {0: (0.1, seg_start[0] + 0.25), 1: (arrive[0], seg_start[1] + 0.25),
                   2: (arrive[1], seg_start[2] + 0.25), 3: (arrive[2], tick_t[-1] + 0.15)}
    for i, (a, b) in lit_windows.items():
        css.append(
            f"@keyframes lit{i}{{0%,{pct(a - .05)}{{opacity:0}}{pct(a + .15)},{pct(b - .1)}{{opacity:1}}"
            f"{pct(b + .35)},100%{{opacity:0}}}}"
            f".lit{i}{{animation:lit{i} {LOOP}s ease-in-out infinite}}"
        )
    # caret in the agents box: blinks only while that box is lit
    a, b = lit_windows[2]
    frames = [f"0%,{pct(a)}{{opacity:0}}"]
    t, on = a + .05, True
    while t < b:
        frames.append(f"{pct(t)}{{opacity:{1 if on else 0}}}")
        t, on = t + .2, not on
    frames.append(f"{pct(t)},100%{{opacity:0}}")
    css.append(
        f"@keyframes caret{{{''.join(frames)}}}"
        f".caret{{opacity:0;animation:caret {LOOP}s steps(1,end) infinite}}"
    )
    # ticks: pending until their moment, green through the rest of the loop, reset at the end
    for k, t in enumerate(tick_t):
        css.append(
            f"@keyframes tick{k}{{0%,{pct(t)}{{opacity:0;transform:scale(.55)}}"
            f"{pct(t + .22)}{{opacity:1;transform:scale(1)}}"
            f"{pct(6.3)}{{opacity:1;transform:scale(1)}}{pct(6.6)},100%{{opacity:0;transform:scale(1)}}}}"
            f".tick{k}{{transform-box:fill-box;transform-origin:center;animation:tick{k} {LOOP}s {EASE} infinite}}"
        )
    # gate box settles green once all four pass, until the pulse has moved on
    g0, g1 = tick_t[-1] + 0.15, arrive[3]
    css.append(
        f"@keyframes okb{{0%,{pct(g0)}{{opacity:0}}{pct(g0 + .3)},{pct(g1)}{{opacity:1}}{pct(g1 + .6)},100%{{opacity:0}}}}"
        f".okb{{animation:okb {LOOP}s ease-in-out infinite}}"
    )
    # ship glows ember briefly
    s0 = arrive[3] - 0.05
    css.append(
        f"@keyframes ship{{0%,{pct(s0)}{{opacity:0}}{pct(ship_peak)}{{opacity:1}}"
        f"{pct(ship_peak + .3)}{{opacity:1}}{pct(6.3)},100%{{opacity:0}}}}"
        f".shipglow{{animation:ship {LOOP}s ease-in-out infinite}}"
    )
    doc.css(*css)
    doc.defs(
        '<linearGradient id="edge" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".12"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="trail" x1="-16" y1="0" x2="0" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{SIGNAL}" stop-opacity="0"/><stop offset="1" stop-color="{SIGNAL}"/></linearGradient>'
        f'<radialGradient id="pglow"><stop offset="0" stop-color="{SIGNAL}" stop-opacity=".75"/>'
        f'<stop offset="1" stop-color="{SIGNAL}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="shiphalo"><stop offset="0" stop-color="{EMBER}" stop-opacity=".28"/>'
        f'<stop offset=".6" stop-color="{EMBER}" stop-opacity=".1"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    return "".join(out), top + bh


def _divider(doc: Doc, y: float, label: str) -> str:
    """Mono label centred on a hairline that fades out toward the grid edges."""
    lsz = 11
    ls = track(lsz)
    lw = width(label, "mono-400", lsz, ls)
    l, r = COL_X[0], COL_X[2] + COL_W
    gap = 18
    a1, a2 = CX - lw / 2 - gap, CX + lw / 2 + gap
    doc.defs(
        f'<linearGradient id="ruleL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{LINE_2}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="{LINE_2}" stop-opacity=".55"/></linearGradient>'
        f'<linearGradient id="ruleR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{LINE_2}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{LINE_2}" stop-opacity="0"/></linearGradient>'
    )
    mid = y - cap("mono-400", lsz) / 2
    return (
        f'<rect x="{n(l)}" y="{n(mid - .5)}" width="{n(a1 - l)}" height="1" fill="url(#ruleL)"/>'
        f'<rect x="{n(a2)}" y="{n(mid - .5)}" width="{n(r - a2)}" height="1" fill="url(#ruleR)"/>'
        # centre the ink, not the advance (browsers add tracking after the last glyph)
        + doc.text(CX - lw / 2, y, label, face="mono-400", size=lsz, fill=TEXT_3, ls=ls)
    )


def _outro(doc: Doc, y: float) -> tuple[str, float]:
    lines = ["AI agents (Claude Code, Kiro) build to my spec.", "Nothing merges until the tests and budgets pass."]
    lh = 25
    out = [doc.text(CX, y + i * lh, t, size=16, fill=TEXT_2, anchor="middle") for i, t in enumerate(lines)]
    y += lh * (len(lines) - 1) + 42
    label = "This site was built the same way"
    size = 17
    lw = width(label, "sans-650", size, -0.1)
    aw = width("→", "sans-400", size)
    x0 = CX - (lw + 8 + aw) / 2
    doc.css(
        "@keyframes nudge{0%,70%,100%{transform:translateX(0)}82%{transform:translateX(4px)}}",
        f".nudge{{animation:nudge 3.5s {EASE} infinite}}",
    )
    out.append(doc.text(x0, y, label, face="sans-650", size=size, fill=EMBER, ls=-0.1))
    out.append(doc.text(x0 + lw + 8, y, "→", face="sans-400", size=size, fill=EMBER, cls="nudge"))
    return "".join(out), y


# ---------------------------------------------------------------------------
def principles() -> str:
    doc = Doc(
        W, 100,
        "How I build — Rules first. Model last. Proof always.",
        "Three principles, each with its proof: Rules decide (code makes the calls that must be right every time: "
        "ledger checks, range bars and scores, schedules; proof: Payments that explain themselves, Diagnostics "
        "Summarizer). The model handles real ambiguity, and gets checked (a model only gets the parts rules cannot "
        "settle, and its output is checked against the source of truth before anyone sees it; proof: Payments that "
        "explain themselves, A daily letter that must never fail or repeat). Tests are the contract (a change ships "
        "when the tests and budgets pass, not when it looks done; proof: A daily letter that must never fail or "
        "repeat). Pipeline: 01 Spec, 02 Plan, 03 AI agents build to my spec (Claude Code, Kiro), 04 Tests and "
        "gates, 05 Ship. AI agents (Claude Code, Kiro) build to my spec. Nothing merges until the tests and "
        "budgets pass. This site was built the same way.",
    )
    body = []
    title_y = 84
    body.append(_title(doc, title_y))
    svg, y = _subtitle(doc, title_y + 45)
    body.append(svg)
    cols_top = y + 64
    svg, col_bottoms = _columns(doc, cols_top)
    body.append(svg)
    div_y = max(col_bottoms) + 58
    body.append(_divider(doc, div_y, "PIPELINE"))
    pipe_top = div_y + 34
    svg, y = _pipeline(doc, pipe_top)
    body.append(svg)
    pipe_bottom = y
    svg, y = _outro(doc, y + 46)
    body.append(svg)
    H = round(y + 56)
    doc.h = H
    fh = H - 2 * GUTTER
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{fh}" rx="20"/></clipPath>')
    doc.add(
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{fh}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">',
        _field(doc, H, [
            # empty regions only: the corners beside the title, under the short columns, beside the outro
            (40, 30, 165, 190), (745, 30, 860, 190),
            (60, col_bottoms[0] + 24, 270, div_y - 22), (630, col_bottoms[2] + 24, 840, div_y - 22),
            (40, pipe_bottom + 28, 250, H - 30), (650, pipe_bottom + 28, 860, H - 30),
        ]),
        "</g>",
        *body,
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{fh - 1}" rx="19.5" stroke="{LINE_1}"/>',
    )
    return doc.render()


def build() -> dict[str, str]:
    return {"principles.svg": principles()}
