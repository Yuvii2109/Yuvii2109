"""Featured case study card: "Payments that explain themselves".

Mirrors the portfolio's featured work card: a dark media panel holding the
EXPLAINERPAY grounding stat and the vertical flow (rules first, model last,
G4 gate in ember), next to the title, the metric block and the meta row.

Showpiece loop (CSS keyframes, 14 s = two 7 s passes):
  pass A - a packet leaves "Failed payment", the rules check it, the model
           drafts it and writes a digit; G4 flashes and kicks it out sideways
           with a REJECTED blip, and the G4 log line lights up.
  pass B - the same journey with a clean draft: it clears G4, the other
           eight rules tick green, and "Explanation" lights up (slots filled).
Static state (no CSS animation): the complete diagram, no packet visible.
"""

from __future__ import annotations

import fonts
from kit import (
    BG_0, BG_1, DANGER, EMBER, EMBER_DEEP, EMBER_HI, FULL_W, GUTTER, HEADING,
    LINE_1, LINE_2, OK, SIGNAL, TEXT_1, TEXT_2, TEXT_3, TEXT_4,
    Doc, arrow_down, card, chip, n, track, width,
)

W, H = FULL_W, 516
CX0, CY0, CW, CH = GUTTER, GUTTER, W - 2 * GUTTER, H - 2 * GUTTER

# One padding everywhere: card edge -> media panel, media -> text column,
# text column -> card edge (as on the site's featured card).
PAD = 24
TW = 372  # text column width (the meta row needs 367)
MX, MY = CX0 + PAD, CY0 + PAD
MW, MH = CW - 3 * PAD - TW, CH - 2 * PAD
MR = 12
IN = 24  # inner padding of the media panel
LX = MX + IN  # left edge of the stat column

# text column
TX = MX + MW + PAD

# flow column
NW, NH = 164, 42  # node size
DIA = 17  # half-diagonal of the G4 diamond
FLOW_CX = MX + MW - 112  # spine x: keeps "G4 / no digits" 16 units inside the panel
BOX_PAD = 10  # dashed MODEL box padding around "Model drafts"

# animation
LOOP = 14.0  # seconds: two 7 s passes
HALF = LOOP / 2
LIN = f"{LOOP:g}s linear infinite"


# ---------------------------------------------------------------------------
# geometry
# ---------------------------------------------------------------------------
def _flow_geometry() -> dict[str, float]:
    """Vertical positions of every flow element (absolute y), filling the panel."""
    top, bottom = MY + IN, MY + MH - IN
    extra = 12  # the rules -> model arrow is longer: it carries "none fits"
    fixed = 5 * NH + 2 * DIA + 2 * BOX_PAD
    a = (bottom - top - fixed - extra) / 5
    g: dict[str, float] = {"fail": top}
    g["rules"] = g["fail"] + NH + a
    g["box"] = g["rules"] + NH + a + extra
    g["model"] = g["box"] + BOX_PAD
    g["box_b"] = g["model"] + NH + BOX_PAD
    g["dia"] = g["box_b"] + a + DIA
    g["gates"] = g["dia"] + DIA + a
    g["expl"] = g["gates"] + NH + a
    g["bottom"] = g["expl"] + NH
    return g


G = _flow_geometry()


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _kf(name: str, frames: list[tuple[float, str]]) -> str:
    """@keyframes from (seconds, declarations) pairs over the LOOP."""
    body = "".join(f"{n(t / LOOP * 100)}%{{{decl}}}" for t, decl in frames)
    return f"@keyframes {name}{{{body}}}"


def _pulse(on: list[tuple[float, float]], *, fin: float = 0.2, fout: float = 0.45,
           peak: float = 1.0) -> list[tuple[float, str]]:
    """Opacity frames: 0 except during each (start, end) window."""
    fr = [(0.0, "opacity:0")]
    for a, b in on:
        fr += [(max(a - fin, 0.001), "opacity:0"), (a, f"opacity:{n(peak)}"),
               (b, f"opacity:{n(peak)}"), (min(b + fout, LOOP - 0.001), "opacity:0")]
    fr.append((LOOP, "opacity:0"))
    return fr


def _animate(doc: Doc, cls: str, windows: list[tuple[float, float]], **kw) -> None:
    doc.css(_kf(f"k-{cls}", _pulse(windows, **kw)), f".{cls}{{animation:k-{cls} {LIN}}}")


def _diamond_path(cx: float, cy: float, h: float, r: float = 3.0) -> str:
    """Diamond with softly rounded corners."""
    k = r / 2
    pts = [(cx, cy - h), (cx + h, cy), (cx, cy + h), (cx - h, cy)]
    d = []
    for i, (px, py) in enumerate(pts):
        prev_x, prev_y = pts[i - 1]
        next_x, next_y = pts[(i + 1) % 4]
        ax, ay = px + (prev_x - px) * k / h, py + (prev_y - py) * k / h
        bx, by = px + (next_x - px) * k / h, py + (next_y - py) * k / h
        d.append(f"{'M' if i == 0 else 'L'}{n(ax)} {n(ay)}Q{n(px)} {n(py)} {n(bx)} {n(by)}")
    return "".join(d) + "Z"


def _arrow_glyph(x: float, y: float, w: float, color: str) -> str:
    """Small right arrow drawn as a path (the mono cut has no arrow glyph)."""
    return (
        f'<path d="M{n(x)} {n(y)}H{n(x + w)}M{n(x + w - 3.6)} {n(y - 3.6)}L{n(x + w)} {n(y)}L{n(x + w - 3.6)} {n(y + 3.6)}" '
        f'stroke="{color}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# ---------------------------------------------------------------------------
# timeline (seconds within a 7 s pass)
# ---------------------------------------------------------------------------
T = {
    "appear": 0.25, "fail_out": 0.55,
    "rules_in": 1.24, "rules_out": 1.65,
    "model_in": 2.59, "model_out": 3.1,
    "gate": 3.85,
    # pass A
    "kick": 4.05, "kicked": 4.6,
    # pass B
    "gate_out": 4.0, "gates_in": 4.7, "gates_out": 5.15, "expl_in": 5.84,
}


# ---------------------------------------------------------------------------
# media panel
# ---------------------------------------------------------------------------
def _media_backdrop(doc: Doc) -> str:
    doc.defs(
        f'<clipPath id="media"><rect x="{MX}" y="{MY}" width="{MW}" height="{MH}" rx="{MR}"/></clipPath>'
        f'<pattern id="mdots" width="18" height="18" patternUnits="userSpaceOnUse" x="{MX}" y="{MY}">'
        f'<circle cx="9" cy="9" r=".9" fill="{TEXT_4}" fill-opacity=".5"/></pattern>'
        '<radialGradient id="mfade" cx=".3" cy=".4" r=".8">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".75"/>'
        '<stop offset=".6" stop-color="#fff" stop-opacity=".25"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="mmask"><rect x="{MX}" y="{MY}" width="{MW}" height="{MH}" fill="url(#mfade)"/></mask>'
        f'<radialGradient id="mwarm" cx=".2" cy=".28" r=".6">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".14"/>'
        f'<stop offset=".5" stop-color="#7a3d12" stop-opacity=".05"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
    )
    doc.css(
        "@keyframes breathe{0%,100%{opacity:.55}50%{opacity:1}}",
        ".warm{animation:breathe 7s ease-in-out infinite}",
    )
    return (
        f'<rect x="{MX}" y="{MY}" width="{MW}" height="{MH}" rx="{MR}" fill="{BG_0}"/>'
        '<g clip-path="url(#media)">'
        f'<rect class="warm" x="{MX}" y="{MY}" width="{MW}" height="{MH}" fill="url(#mwarm)"/>'
        f'<rect x="{MX}" y="{MY}" width="{MW}" height="{MH}" fill="url(#mdots)" mask="url(#mmask)"/>'
        "</g>"
        f'<rect x="{MX + .5}" y="{MY + .5}" width="{MW - 1}" height="{MH - 1}" rx="{MR - .5}" stroke="{LINE_1}"/>'
    )


def _media_stat(doc: Doc) -> str:
    """Eyebrow, big ember 9, sentence, COUNT; the G1-G9 strip; the G4 log line."""
    x = LX
    out = []
    lsz = 10.5
    _, _, lcap = fonts.metrics("mono-400", lsz)
    eb = G["fail"] + lcap  # cap top on the first node's top edge
    out.append(doc.text(x, eb, "EXPLAINERPAY · GROUNDING", face="mono-400", size=lsz,
                        fill=TEXT_3, ls=track(lsz, 0.16)))

    nsz = 124
    _, _, ncap = fonts.metrics("display-650", nsz)
    doc.defs(
        '<linearGradient id="ember9" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{EMBER_HI}"/><stop offset=".45" stop-color="{EMBER}"/>'
        f'<stop offset="1" stop-color="{EMBER_DEEP}"/></linearGradient>'
        f'<radialGradient id="glow9"><stop offset="0" stop-color="{EMBER}" stop-opacity=".3"/>'
        f'<stop offset=".5" stop-color="{EMBER}" stop-opacity=".08"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    nb = eb + 30 + ncap
    nine_w = width("9", "display-650", nsz)
    out.append(
        f'<ellipse class="warm" cx="{n(x + nine_w / 2)}" cy="{n(nb - ncap / 2)}" rx="{n(nine_w * 1.2)}" '
        f'ry="{n(ncap * .85)}" fill="url(#glow9)"/>'
    )
    out.append(doc.text(x - 2, nb, "9", face="display-650", size=nsz, fill="url(#ember9)", ls=-2))
    sy = nb + 31
    for i, line in enumerate(["rules check every model", "answer before any of it", "is believed"]):
        out.append(doc.text(x, sy + i * 24, line, face="sans-400", size=17, fill=TEXT_1, ls=-0.1))
    svg, _ = chip(doc, x, sy + 48 + 17, "Count")
    out.append(svg)

    # the nine rules as one segmented strip, top-aligned with the G1-G3, G5-G9 node
    # (which also leaves equal gaps above and below it in this column)
    out.append(_rule_strip(doc, x, G["gates"]))

    # G4 log line, last baseline on the last node's bottom; lights up on a rejection.
    # It needs two lines here, so the second hangs under "model" like a log continuation.
    msz = 11.5
    l2 = G["bottom"] - 2
    l1 = l2 - 19
    ind = width("G4: ", "mono-400", msz, 0.4)
    w1 = width("G4: model wrote a digit", "mono-400", msz, 0.4)
    out.append(
        f'<rect class="logl" opacity="0" x="{n(x - 9)}" y="{n(l1 - 16)}" width="{n(w1 + 18)}" height="{n(l2 - l1 + 25)}" '
        f'rx="6" fill="{EMBER}" fill-opacity=".1" stroke="{EMBER}" stroke-opacity=".5"/>'
    )
    out.append(doc.text(x, l1, "G4: model wrote a digit", face="mono-400", size=msz, fill=EMBER, ls=0.4))
    out.append(_arrow_glyph(x + ind + 1, l2 - 3.8, 13, EMBER))
    out.append(doc.text(x + ind + 22, l2, "rejected", face="mono-400", size=msz, fill=EMBER, ls=0.4))
    return "".join(out)


STRIP_H = 26  # height of the G1-G9 segmented strip
STRIP_SEG = 22.4  # width of one rule segment


def _rule_strip(doc: Doc, x: float, y: float) -> str:
    """The nine rules G1..G9 as one segmented strip (one set, nine checks).
    G4 is the ember 'selected' segment. In pass B every segment ticks green as
    the clean draft clears the gates; in pass A G4 turns red."""
    seg, h = STRIP_SEG, STRIP_H
    lsz = 10.5
    _, _, cap = fonts.metrics("mono-400", lsz)
    tw = seg * 9
    out = [
        f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(tw - 1)}" height="{h - 1}" rx="7" '
        f'fill="{BG_1}" stroke="{LINE_2}" stroke-opacity=".55"/>'
    ]
    # short hairline dividers; none next to the inset G4 segment
    for i in range(1, 9):
        if i in (3, 4):
            continue
        dx = x + i * seg
        out.append(f'<path d="M{n(dx)} {n(y + 7)}V{n(y + h - 7)}" stroke="{LINE_1}"/>')
    o = HALF
    ty = y + h / 2 + cap / 2
    for i in range(9):
        sx = x + i * seg
        label = f"G{i + 1}"
        g4 = i == 3
        inset = f'x="{n(sx + 2.5)}" y="{n(y + 2.5)}" width="{n(seg - 5)}" height="{n(h - 5)}" rx="4.5"'
        if g4:
            out.append(f'<rect {inset} fill="{EMBER}" fill-opacity=".12" stroke="{EMBER}" stroke-opacity=".7"/>')
        out.append(doc.text(sx + seg / 2, ty, label, face="mono-400", size=lsz,
                            fill=EMBER if g4 else TEXT_3, anchor="middle"))
        # green tick-over (pass B)
        cls = f"rc{i + 1}"
        start = o + T["gate"] + 0.05 if g4 else o + T["gates_in"] + 0.05 * (i if i < 3 else i - 1)
        _animate(doc, cls, [(start, o + T["expl_in"] + 0.6)], fin=0.12, fout=0.4)
        out.append(
            f'<g class="{cls}" opacity="0"><rect {inset} fill="{OK}" fill-opacity=".14" stroke="{OK}" stroke-opacity=".85"/>'
            + doc.text(sx + seg / 2, ty, label, face="mono-400", size=lsz, fill=OK, anchor="middle")
            + "</g>"
        )
        if g4:  # red flash (pass A)
            _animate(doc, "rc4x", [(T["gate"], T["kicked"] + 0.9)], fin=0.08, fout=0.5)
            out.append(
                f'<g class="rc4x" opacity="0"><rect {inset} fill="{DANGER}" fill-opacity=".2" stroke="{DANGER}"/>'
                + doc.text(sx + seg / 2, ty, label, face="mono-700", size=lsz, fill=DANGER, anchor="middle")
                + "</g>"
            )
    return "".join(out)


# ---------------------------------------------------------------------------
# flow
# ---------------------------------------------------------------------------
def _node(doc: Doc, cx: float, y: float, title: str, sub: str, *, pill: bool, hl: str,
          hl_color: str = SIGNAL, extra: str = "") -> str:
    x = cx - NW / 2
    r = NH / 2 if pill else 9
    shape = f'x="{n(x + .5)}" y="{n(y + .5)}" width="{NW - 1}" height="{NH - 1}" rx="{n(r)}"'
    return (
        f'<rect {shape} fill="{BG_1}" stroke="{LINE_2}" stroke-opacity=".8"/>'
        f'<rect class="{hl}" opacity="0" {shape} fill="{hl_color}" fill-opacity=".1" stroke="{hl_color}" stroke-width="1.4"/>'
        + doc.text(cx, y + 18.5, title, face="sans-650", size=14, fill=TEXT_1, anchor="middle", ls=-0.1)
        + doc.text(cx, y + 33.5, sub, face="mono-400", size=11.5, fill=TEXT_2, anchor="middle", ls=0.3)
        + extra
    )


def _flow(doc: Doc) -> str:
    cx = FLOW_CX
    out = []
    for y1, y2 in [
        (G["fail"] + NH, G["rules"]),
        (G["rules"] + NH, G["model"]),
        (G["model"] + NH, G["dia"] - DIA - 1),
        (G["dia"] + DIA + 1, G["gates"]),
        (G["gates"] + NH, G["expl"]),
    ]:
        out.append(arrow_down(cx, y1, y2 - 1, head=4.6))
    mid = (G["rules"] + NH + G["box"]) / 2
    out.append(doc.text(cx + 11, mid + 4, "none fits", face="mono-400", size=11.5, fill=TEXT_2, ls=0.3))

    # dashed MODEL box: stroke only, so the packet shows as it crosses the border
    bx, bw = cx - NW / 2 - BOX_PAD, NW + 2 * BOX_PAD
    bh = G["box_b"] - G["box"]
    box = f'x="{n(bx)}" y="{n(G["box"])}" width="{n(bw)}" height="{n(bh)}" rx="13"'
    out.append(
        f'<rect {box} stroke="{TEXT_3}" stroke-opacity=".75" stroke-dasharray="4 3.5"/>'
        f'<rect class="mbox" opacity="0" {box} stroke="{TEXT_1}" stroke-width="1.3" stroke-dasharray="4 3.5"/>'
    )
    msz = 10.5
    lab_w = width("MODEL", "mono-400", msz, track(msz, 0.14))
    out.append(
        f'<rect x="{n(bx + 10)}" y="{n(G["box"] - 6)}" width="{n(lab_w + 10)}" height="12" fill="{BG_0}"/>'
        + doc.text(bx + 15, G["box"] + 3.8, "MODEL", face="mono-400", size=msz, fill=TEXT_2, ls=track(msz, 0.14))
    )

    out.append(_packets(doc))

    out.append(_node(doc, cx, G["fail"], "Failed payment", "hops on record", pill=True, hl="hl-fail"))
    out.append(_node(doc, cx, G["rules"], "Rules first", "code, then rule", pill=False, hl="hl-rules"))
    out.append(_node(doc, cx, G["model"], "Model drafts", "writes slots", pill=False, hl="hl-model"))
    out.append(_gate(doc, cx))
    out.append(_node(doc, cx, G["gates"], "G1-G3, G5-G9", "drop or reject", pill=False, hl="hl-gates"))
    ey = G["expl"]
    lit = (
        f'<g class="hl-expl" opacity="0">'
        + doc.text(cx, ey + 33.5, "slots filled", face="mono-400", size=11.5, fill=OK, anchor="middle", ls=0.3)
        + f'<path d="M{n(cx + NW / 2 - 28)} {n(ey + NH / 2)}l4 4 8.5-9" stroke="{OK}" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round"/></g>'
    )
    out.append(_node(doc, cx, ey, "Explanation", "slots filled", pill=True, hl="hl-expl", hl_color=OK, extra=lit))

    # highlight windows (the top of the journey is shared by both passes)
    def both(a: float, b: float) -> list[tuple[float, float]]:
        return [(a, b), (a + HALF, b + HALF)]

    o = HALF
    _animate(doc, "hl-fail", both(0.12, T["fail_out"] + 0.1))
    _animate(doc, "hl-rules", both(T["rules_in"] - 0.1, T["rules_out"] + 0.05))
    _animate(doc, "hl-model", both(T["model_in"] - 0.1, T["model_out"] + 0.05))
    _animate(doc, "hl-gates", [(o + T["gates_in"] - 0.1, o + T["gates_out"] + 0.05)])
    _animate(doc, "hl-expl", [(o + T["expl_in"] - 0.05, o + T["expl_in"] + 0.75)], fout=0.3)
    doc.css(
        _kf("k-mbox", _pulse(both(T["model_in"] - 0.5, T["model_out"] + 0.1))),
        "@keyframes march{to{stroke-dashoffset:-15}}",
        f".mbox{{animation:k-mbox {LIN},march 1s linear infinite}}",
    )
    return "".join(out)


def _gate(doc: Doc, cx: float) -> str:
    cy = G["dia"]
    doc.defs(
        '<linearGradient id="gem" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{EMBER_HI}"/><stop offset="1" stop-color="{EMBER}"/></linearGradient>'
        f'<radialGradient id="gemglow"><stop offset="0" stop-color="{EMBER}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    ring = _diamond_path(cx, cy, DIA + 3, 4)
    out = [
        f'<circle class="warm" cx="{n(cx)}" cy="{n(cy)}" r="{DIA * 2}" fill="url(#gemglow)"/>',
        f'<path class="g4ring" opacity="0" d="{ring}" stroke="{DANGER}" stroke-width="1.6"/>',
        f'<path class="g4ok" opacity="0" d="{ring}" stroke="{OK}" stroke-width="1.4"/>',
        f'<path d="{_diamond_path(cx, cy, DIA, 3.2)}" fill="url(#gem)"/>',
        f'<path class="g4hot" opacity="0" d="{_diamond_path(cx, cy, DIA, 3.2)}" fill="{DANGER}"/>',
    ]
    lx = cx + DIA + 11
    out.append(doc.text(lx, cy - 3, "G4", face="sans-650", size=14, fill=TEXT_1, ls=-0.1))
    out.append(doc.text(lx, cy + 13, "no digits", face="mono-400", size=11.5, fill=TEXT_2, ls=0.3))

    # REJECTED blip, centred over where the kicked packet comes to rest
    rsz = 10.5
    rw = width("REJECTED", "mono-700", rsz, track(rsz, 0.12)) + 14
    rx = cx + KICK[0] - rw / 2
    ry = cy - 31
    out.append(
        f'<g class="rej" opacity="0">'
        f'<rect x="{n(rx + .5)}" y="{n(ry + .5)}" width="{n(rw - 1)}" height="19" rx="4" fill="{BG_0}"/>'
        f'<rect x="{n(rx + .5)}" y="{n(ry + .5)}" width="{n(rw - 1)}" height="19" rx="4" fill="{DANGER}" '
        f'fill-opacity=".12" stroke="{DANGER}" stroke-opacity=".75"/>'
        + doc.text(rx + 7, ry + 13.6, "REJECTED", face="mono-700", size=rsz, fill=DANGER, ls=track(rsz, 0.12))
        + "</g>"
    )

    g = T["gate"]
    o = HALF
    _animate(doc, "g4hot", [(g, g + 0.45)], fin=0.06, fout=0.5, peak=0.85)
    _animate(doc, "rej", [(T["kick"] + 0.05, T["kicked"] + 1.0)], fin=0.15, fout=0.5)
    _animate(doc, "logl", [(T["kick"] + 0.05, T["kicked"] + 1.6)], fin=0.2, fout=0.6)
    _animate(doc, "g4ok", [(o + g - 0.05, o + T["gate_out"] + 0.1)], fin=0.1, fout=0.4)
    ring_kf = [
        (0.0, "opacity:0;transform:scale(1)"), (g - 0.01, "opacity:0;transform:scale(1)"),
        (g, "opacity:1;transform:scale(1)"), (g + 0.9, "opacity:0;transform:scale(2.1)"),
        (LOOP, "opacity:0;transform:scale(2.1)"),
    ]
    doc.css(
        _kf("k-ring", ring_kf),
        f".g4ring{{transform-box:fill-box;transform-origin:center;"
        f"animation:k-ring {LOOP:g}s cubic-bezier(.16, 1, .3, 1) infinite}}",
    )
    return "".join(out)


KICK = (-62.0, 0.0)  # where pass A's packet is thrown, relative to the gate centre


def _packets(doc: Doc) -> str:
    """Two packets on one 14 s timeline: A (digit, rejected) then B (clean, accepted)."""
    cx = FLOW_CX
    y0 = G["fail"] + NH / 2

    def top(k: str) -> float:
        return G[k] - y0

    def mid(k: str) -> float:
        return G[k] + NH / 2 - y0

    def bot(k: str) -> float:
        return G[k] + NH - y0

    dia = G["dia"] - y0
    edge = 0.12  # time to cross from a node's edge to its centre (hidden)

    def tr(y: float, x: float = 0.0, ease: str = "linear") -> str:
        return f"transform:translate({n(x)}px,{n(y)}px);animation-timing-function:{ease}"

    def journey(o: float) -> list[tuple[float, str]]:
        return [
            (o, tr(0)), (o + T["fail_out"], tr(0)), (o + T["fail_out"] + edge, tr(bot("fail") - mid("fail"))),
            (o + T["rules_in"] - edge, tr(top("rules"))), (o + T["rules_in"], tr(mid("rules"))),
            (o + T["rules_out"], tr(mid("rules"))), (o + T["rules_out"] + edge, tr(bot("rules"))),
            (o + T["model_in"] - edge, tr(top("model"))), (o + T["model_in"], tr(mid("model"))),
            (o + T["model_out"], tr(mid("model"))), (o + T["model_out"] + edge, tr(bot("model"))),
            (o + T["gate"] - edge, tr(dia - DIA)), (o + T["gate"], tr(dia)),
        ]

    a_move = [(0.0, tr(0))] + journey(0.0)[1:] + [
        (T["kick"], tr(dia, ease="cubic-bezier(.2, .9, .3, 1)")),
        (T["kicked"], tr(dia + KICK[1], KICK[0])),
        (LOOP, tr(dia + KICK[1], KICK[0])),
    ]
    o = HALF
    b_move = [(0.0, tr(0))] + journey(o) + [
        (o + T["gate_out"], tr(dia)), (o + T["gate_out"] + edge, tr(dia + DIA)),
        (o + T["gates_in"] - edge, tr(top("gates"))), (o + T["gates_in"], tr(mid("gates"))),
        (o + T["gates_out"], tr(mid("gates"))), (o + T["gates_out"] + edge, tr(bot("gates"))),
        (o + T["expl_in"] - edge, tr(top("expl"))), (o + T["expl_in"], tr(mid("expl"))),
        (LOOP, tr(mid("expl"))),
    ]

    def vis(on: float, off: float, fade: float) -> list[tuple[float, str]]:
        return [(0.0, "opacity:0"), (on - 0.2, "opacity:0"), (on, "opacity:1"), (off, "opacity:1"),
                (off + fade, "opacity:0"), (LOOP, "opacity:0")]

    swap = (T["model_in"] + T["model_out"]) / 2  # colour change happens out of sight
    step = [
        ("aMove", a_move), ("bMove", b_move),
        ("aVis", vis(T["appear"], T["kicked"] + 0.35, 0.6)),
        ("bVis", vis(o + T["appear"], o + T["expl_in"] - 0.1, 0.2)),
        ("aClean", [(0.0, "opacity:1"), (swap, "opacity:1"), (swap + .01, "opacity:0"), (LOOP - .01, "opacity:0"),
                    (LOOP, "opacity:1")]),
        ("aDigit", [(0.0, "opacity:0"), (swap, "opacity:0"), (swap + .01, "opacity:1"), (LOOP, "opacity:1")]),
        ("aHit", [(0.0, "opacity:0"), (T["kick"] - 0.05, "opacity:0"), (T["kick"] + 0.15, "opacity:1"),
                  (LOOP, "opacity:1")]),
        ("aTrail", [(0.0, "opacity:1"), (T["gate"] - 0.05, "opacity:1"), (T["gate"], "opacity:0"),
                    (LOOP - .01, "opacity:0"), (LOOP, "opacity:1")]),
    ]
    for name, frames in step:
        doc.css(_kf(name, frames))
    doc.css(
        f".pkA{{animation:aMove {LIN},aVis {LIN}}}.pkB{{animation:bMove {LIN},bVis {LIN}}}",
        f".aClean{{animation:aClean {LIN}}}.aDigit{{animation:aDigit {LIN}}}"
        f".aHit{{animation:aHit {LIN}}}.aTrail{{animation:aTrail {LIN}}}",
    )

    for gid, c in (("pglow", SIGNAL), ("pember", EMBER), ("pdanger", DANGER)):
        doc.defs(
            f'<radialGradient id="{gid}"><stop offset="0" stop-color="#fff" stop-opacity=".95"/>'
            f'<stop offset=".28" stop-color="{c}" stop-opacity=".65"/>'
            f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
        )
    doc.defs(
        '<linearGradient id="trail" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{SIGNAL}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="#eafdff" stop-opacity=".95"/></linearGradient>'
    )

    def dot(glow: str, core: str) -> str:
        return (
            f'<circle cx="{cx}" cy="{n(y0)}" r="15" fill="url(#{glow})"/>'
            f'<circle cx="{cx}" cy="{n(y0)}" r="3.8" fill="{core}"/>'
        )

    trail = f'<rect x="{n(cx - 1.3)}" y="{n(y0 - 34)}" width="2.6" height="31" rx="1.3" fill="url(#trail)"/>'
    a = (
        '<g class="pkA" opacity="0">'
        f'<g class="aTrail">{trail}</g>'
        f'<g class="aClean">{dot("pglow", "#f4feff")}</g>'
        f'<g class="aDigit" opacity="0">{dot("pember", "#fff4e6")}</g>'
        f'<g class="aHit" opacity="0">{dot("pdanger", "#fff0ef")}</g>'
        "</g>"
    )
    b = f'<g class="pkB" opacity="0">{trail}{dot("pglow", "#f4feff")}</g>'
    return a + b


# ---------------------------------------------------------------------------
# text column
# ---------------------------------------------------------------------------
def _glint9(doc: Doc, x: float, y: float, size: float) -> str:
    """The hero's light band sweeping across the silver 9 (same as the metric
    glint on the other work cards). Static state: the band waits off to the
    left of the glyph, so nothing shows without SMIL."""
    gw = width("9", "display-650", size)
    doc.defs(
        f'<linearGradient id="shine9" gradientUnits="userSpaceOnUse" x1="{n(x - 110)}" y1="{n(y - 40)}" x2="{n(x - 30)}" y2="{n(y)}">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{EMBER_HI}" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" '
        f'values="0 0;0 0;{n(gw + 160)} 0;{n(gw + 160)} 0" keyTimes="0;.6;.85;1" dur="9s" '
        f'begin="1.4s" repeatCount="indefinite"/></linearGradient>'
    )
    return doc.text(x, y, "9", face="display-650", size=size, fill="url(#shine9)", ls=-1)


def _text(doc: Doc) -> str:
    x = TX
    out = []
    # title: cap top on the first node's top edge (and the eyebrow's cap top)
    tsz, tlh, tls = 30, 36, -0.65
    _, _, tcap = fonts.metrics("sans-650", tsz)
    y = G["fail"] + tcap
    title = ["Payments that explain", "themselves"]
    assert max(width(t, "sans-650", tsz, tls) for t in title) <= TW
    for i, line in enumerate(title):
        out.append(doc.text(x, y + i * tlh, line, face="sans-650", size=tsz, fill=HEADING, ls=tls))
    y += tlh + 36
    one = ["The ledger decides why a payment failed.", "The model only explains."]
    assert max(width(t, "sans-400", 17) for t in one) <= TW
    for i, line in enumerate(one):
        out.append(doc.text(x, y + i * 26, line, face="sans-400", size=17, fill=TEXT_2))
    y += 26 + 25
    out.append(f'<path d="M{n(x)} {n(y + .5)}H{n(x + TW)}" stroke="{LINE_1}"/>')

    # metric block (label size and tracking as on the other work cards)
    lsz, lem = 11, 0.16
    y += 27
    for i, line in enumerate(["Grounding rules checked", "before output is believed"]):
        out.append(doc.text(x, y + i * 17, line.upper(), face="mono-400", size=lsz, fill=TEXT_3, ls=track(lsz, lem)))
    y += 17
    nsz = 52
    _, _, ncap = fonts.metrics("display-650", nsz)
    y += 18 + ncap
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".55" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
    )
    # x = TX puts the 9's ink (lsb 0.026 em) a hair inside the title's P stem: optically flush
    out.append(doc.text(x, y, "9", face="display-650", size=nsz, fill="url(#silver)", ls=-1))
    out.append(_glint9(doc, x, y, nsz))
    nw = width("9", "display-650", nsz, -1)
    usz = 16
    out.append(doc.text(x + nw + 8, y, "rules (G1-G9)", face="sans-400", size=usz, fill=TEXT_2))
    rw = width("rules (G1-G9)", "sans-400", usz)
    svg, _ = chip(doc, x + nw + 8 + rw + 14, y - 16.5, "Count")
    out.append(svg)
    y += 27
    cap_txt = "G4 is designed to reject any digit the model writes"
    assert width(cap_txt, "sans-400", 14) <= TW
    out.append(doc.text(x, y, cap_txt, face="sans-400", size=14, fill=TEXT_3))

    # role + meta (same styles as the other work cards)
    y += 36
    # role name in TEXT_1 semibold, the rest in TEXT_2 (exactly as on the half cards)
    name, rest = "Sole developer", " (39 of 39 commits), personal project"
    assert width(name, "sans-650", 14) + width(rest, "sans-400", 14) <= TW
    out.append(doc.runs(x, y, [
        {"text": name, "face": "sans-650", "size": 14, "fill": TEXT_1},
        {"text": rest, "face": "sans-400", "size": 14, "fill": TEXT_2},
    ]))
    y += 17
    svg, cw = chip(doc, x, y, "Personal")
    out.append(svg)
    msz, mem = 10.5, 0.12
    _, _, mcap = fonts.metrics("mono-400", msz)
    status = "IN PROGRESS · RUNS LOCALLY (DOCKER)"
    assert cw + 12 + width(status, "mono-400", msz, track(msz, mem)) <= TW
    out.append(doc.text(x + cw + 12, y + 11 + mcap / 2, status, face="mono-400",
                        size=msz, fill=TEXT_2, ls=track(msz, mem)))
    y += 22 + 25
    out.append(doc.text(x, y, "2026", face="mono-400", size=msz, fill=TEXT_3, ls=track(msz, mem)))

    # call to action, baseline-aligned with the media panel's log line
    ly = G["bottom"] - 2
    assert ly - y > 30, "text column overflows into the call to action"
    cta = "Read the case study"
    out.append(doc.text(x, ly, cta, face="sans-500", size=16, fill=EMBER, ls=-0.1))
    ax = x + width(cta, "sans-500", 16, -0.1) + 8
    ay = ly - 5.2
    doc.css(
        "@keyframes nudge{0%,100%{transform:translateX(0)}50%{transform:translateX(3px)}}",
        ".nudge{animation:nudge 3s ease-in-out infinite}",
    )
    out.append(
        f'<path class="nudge" d="M{n(ax)} {n(ay)}H{n(ax + 13)}M{n(ax + 8.5)} {n(ay - 4.5)}L{n(ax + 13)} {n(ay)}'
        f'L{n(ax + 8.5)} {n(ay + 4.5)}" stroke="{EMBER}" stroke-width="1.7" stroke-linecap="round" '
        'stroke-linejoin="round"/>'
    )
    return "".join(out)


def featured() -> str:
    doc = Doc(
        W, H,
        "Payments that explain themselves — featured case study",
        "The ledger decides why a payment failed; the model only explains. Flow: a failed payment with its hops "
        "on record goes to rules first (code, then rule). Only when none fits does the model draft an explanation "
        "by writing slots. Gate G4 is designed to reject any digit the model writes, gates G1-G3 and G5-G9 drop or "
        "reject, and "
        "the explanation is shown with its slots filled. 9 grounding rules (G1-G9) are checked before any model "
        "output is believed. Sole developer (39 of 39 commits), personal project; in progress, runs locally "
        "(Docker), 2026.",
    )
    doc.defs(
        f'<clipPath id="cardclip"><rect x="{CX0}" y="{CY0}" width="{CW}" height="{CH}" rx="14"/></clipPath>'
        '<radialGradient id="cwarm" cx="1" cy="0" r="1">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".075"/>'
        f'<stop offset=".6" stop-color="{EMBER}" stop-opacity=".015"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    doc.add(
        card(doc, CX0, CY0, CW, CH),
        f'<rect clip-path="url(#cardclip)" x="{TX - 40}" y="{CY0}" width="{CX0 + CW - TX + 40}" height="{CH * .8:.0f}" '
        'fill="url(#cwarm)"/>',
        _media_backdrop(doc),
        _media_stat(doc),
        _flow(doc),
        _text(doc),
    )
    return doc.render()


def build() -> dict[str, str]:
    return {"work-payments.svg": featured()}
