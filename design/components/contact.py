"""Contact finale panel, the link buttons under it, and the page footer.

contact.svg mirrors the portfolio's contact section: "What do you want
built?" over the dot field, one ember primary action (the whole image links to
the site's #contact form) and the three ways in (Hiring? / Have a project? /
Talk shop) as cards. The real links are the btn-*.svg pills that sit under it
in the README. footer.svg closes the page with the monogram and the principle.
"""

from __future__ import annotations

import math

import brand
import fonts
from kit import (
    BG_0, BG_1, EASE_IN_OUT, EMBER, EMBER_HI, FULL_W, GUTTER, LINE_1, LINE_2, OK, ON_EMBER, R_CONTROL,
    TEXT_1, TEXT_2, TEXT_3, TEXT_4,
    Doc, n, seeded, track,
)
from kit import width as _kit_width

W = FULL_W
FX, FY = GUTTER, GUTTER
CX = W / 2
M = 34  # content margin inside the panel (hero uses 32-36)
HEAD_SIZE = 56  # finale headline: second only to the hero name
CARD_PAD = 22


# ---------------------------------------------------------------------------
# small drawing helpers
# ---------------------------------------------------------------------------
def width(text: str, face: str, size: float, ls: float = 0.0) -> float:
    """kit.width, minus Mona Sans' 'rlig' substitutions (J -> J.ss10, a -> a.ss05).
    HarfBuzz always applies rlig, but the embedded WOFF2 subset does not keep it,
    so Chrome draws the default J and a: kit.width is then ~0.06em short per "a"
    and ~0.22em long per "J" (enough to make "Just the facts ->" visibly gappy)."""
    hb = getattr(fonts, "hb", None)
    if hb is None or not text:
        return _kit_width(text, face, size, ls)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(fonts._hb_font(face), buf, {"kern": True, "liga": True, "rlig": False})
    adv = sum(p.x_advance for p in buf.glyph_positions)
    return adv / fonts.upem(face) * size + ls * max(0, len(text) - 1)


def _cap(face: str, size: float) -> float:
    return fonts.metrics(face, size)[2]


def _arrow_r(x: float, y: float, *, size: float = 11, color: str = EMBER, sw: float = 1.6,
             cls: str | None = None, style: str = "") -> str:
    """Right arrow drawn as a path. (x, y) = left end of the shaft."""
    h = size * 0.4
    c = f' class="{cls}"' if cls else ""
    s = f' style="{style}"' if style else ""
    return (
        f'<path{c}{s} d="M{n(x)} {n(y)}H{n(x + size)}M{n(x + size - h)} {n(y - h)}L{n(x + size)} {n(y)}'
        f'L{n(x + size - h)} {n(y + h)}" stroke="{color}" stroke-width="{n(sw)}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _arrow_ne(x: float, y: float, *, size: float = 8, color: str = EMBER, sw: float = 1.6,
              cls: str | None = None, style: str = "") -> str:
    """North-east arrow (external link). (x, y) = centre of the glyph box."""
    r = size / 2
    c = f' class="{cls}"' if cls else ""
    s = f' style="{style}"' if style else ""
    return (
        f'<path{c}{s} d="M{n(x - r)} {n(y + r)}L{n(x + r)} {n(y - r)}M{n(x - r * .45)} {n(y - r)}'
        f'H{n(x + r)}V{n(y + r * .45)}" stroke="{color}" stroke-width="{n(sw)}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _arrow_d(x: float, y: float, *, size: float = 9, color: str = EMBER, sw: float = 1.4) -> str:
    """Down arrow. (x, y) = top of the shaft."""
    h = size * 0.4
    return (
        f'<path d="M{n(x)} {n(y)}V{n(y + size)}M{n(x - h)} {n(y + size - h)}L{n(x)} {n(y + size)}'
        f'L{n(x + h)} {n(y + size - h)}" stroke="{color}" stroke-width="{n(sw)}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _hgrad(doc: Doc, x0: float, x1: float, stops: list[tuple[float, str, float]]) -> str:
    """Horizontal gradient in user space. objectBoundingBox gradients are dropped on
    zero-height geometry (a horizontal hairline), so lines need this instead."""
    gid = doc.uid("hg")
    doc.defs(
        f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{n(x0)}" y1="0" x2="{n(x1)}" y2="0">'
        + "".join(f'<stop offset="{n(o)}" stop-color="{c}" stop-opacity="{n(a)}"/>' for o, c, a in stops)
        + "</linearGradient>"
    )
    return gid


def _surface(doc: Doc, x: float, y: float, w: float, h: float, *, r: float = 14) -> str:
    """Portfolio card: BG_1, LINE_1 hairline, soft light on the top edge."""
    gid = _hgrad(doc, x + r, x + w - r, [(0, "#fff", 0), (.5, "#fff", .16), (1, "#fff", 0)])
    return (
        f'<rect x="{n(x + .5)}" y="{n(y + .5)}" width="{n(w - 1)}" height="{n(h - 1)}" rx="{n(r)}" '
        f'fill="{BG_1}" stroke="{LINE_1}"/>'
        f'<path d="M{n(x + r)} {n(y + 1)}H{n(x + w - r)}" stroke="url(#{gid})"/>'
    )


def _converge(doc: Doc, y: float, l0: float, l1: float, r0: float, r1: float, *,
              strength: float = .85, dur: float = 6.0, comet: float = 64) -> str:
    """Two ember hairlines that brighten toward a centre element, with a comet
    pulse running inward along each one (the site's "signal" moving to a goal).
    Comets are invisible in their static state, so a frozen render shows just
    the lines."""
    gl = _hgrad(doc, l0, l1, [(0, EMBER, 0), (1, EMBER, strength)])
    gr = _hgrad(doc, r0, r1, [(0, EMBER, strength), (1, EMBER, 0)])
    if not getattr(doc, "_cv", False):
        doc._cv = True
        doc.defs(
            f'<linearGradient id="cometL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{EMBER}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{EMBER_HI}"/></linearGradient>'
            f'<linearGradient id="cometR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{EMBER_HI}"/>'
            f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></linearGradient>'
        )
        doc.css(
            "@keyframes run{0%{transform:translateX(0);opacity:0}12%{opacity:1}58%{opacity:1}"
            "68%{transform:translateX(var(--dx));opacity:0}100%{transform:translateX(var(--dx));opacity:0}}",
            f".comet{{animation:run {dur}s cubic-bezier(.45,0,.55,1) infinite;animation-delay:1.4s}}",
        )
    return (
        f'<path d="M{n(l0)} {n(y)}H{n(l1)}" stroke="url(#{gl})"/>'
        f'<path d="M{n(r0)} {n(y)}H{n(r1)}" stroke="url(#{gr})"/>'
        f'<rect class="comet" style="--dx:{n(l1 - l0 - comet)}px" x="{n(l0)}" y="{n(y - 1)}" width="{n(comet)}" '
        f'height="2" rx="1" fill="url(#cometL)" opacity="0"/>'
        f'<rect class="comet" style="--dx:{n(-(r1 - r0 - comet))}px" x="{n(r1 - comet)}" y="{n(y - 1)}" '
        f'width="{n(comet)}" height="2" rx="1" fill="url(#cometR)" opacity="0"/>'
    )


def _check(x: float, y: float, *, size: float = 10, color: str = OK, sw: float = 1.6) -> str:
    """Tick mark; (x, y) = left of the glyph box, vertical centre."""
    return (
        f'<path d="M{n(x)} {n(y)}L{n(x + size * .36)} {n(y + size * .36)}L{n(x + size)} {n(y - size * .42)}" '
        f'stroke="{color}" stroke-width="{n(sw)}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


# ---------------------------------------------------------------------------
# link buttons (each one is its own <a> in the README)
# ---------------------------------------------------------------------------
BTN_H = 44
BTN_FACE, BTN_SIZE = "sans-500", 15

BUTTONS = [
    # file, label, kind, title, desc
    ("btn-resume.svg", "Résumé (PDF, 144 KB)", "page",
     "Résumé (PDF, 144 KB)", "Download Yuvraj Sachdeva's résumé as a PDF (144 KB)."),
    ("btn-facts.svg", "Just the facts", "page",
     "Just the facts", "The facts page on yuvraj-sachdeva.is-a.dev."),
    ("btn-linkedin.svg", "LinkedIn", "external",
     "LinkedIn", "Yuvraj Sachdeva on LinkedIn."),
    ("btn-github.svg", "GitHub", "external",
     "GitHub", "Yuvraj Sachdeva on GitHub (Yuvii2109)."),
    ("btn-leetcode.svg", "LeetCode", "external",
     "LeetCode", "Yuvraj Sachdeva on LeetCode (yuvii2109)."),
    ("btn-colophon.svg", "Colophon", "page",
     "Colophon", "How yuvraj-sachdeva.is-a.dev was built."),
    ("btn-portfolio.svg", "yuvraj-sachdeva.is-a.dev", "site",
     "yuvraj-sachdeva.is-a.dev", "Yuvraj Sachdeva's portfolio site."),
]


def link_button(label: str, kind: str, title: str, desc: str, *, index: int = 0) -> str:
    """Dark pill: BG_1 fill, LINE_2 hairline, radius 22, TEXT_1 label, ember arrow.
    kind: page (→), external (↗) or site (live pip + ↗)."""
    h = BTN_H
    tw = width(label, BTN_FACE, BTN_SIZE)
    pad_l, pad_r, gap = 22, 20, 9
    lead = 15 if kind == "site" else 0
    aw = 11 if kind == "page" else 9
    raw = pad_l + lead + tw + gap + aw + pad_r
    w = math.ceil(raw)
    doc = Doc(w, h, title, desc)
    cy = h / 2
    ty = cy + _cap(BTN_FACE, BTN_SIZE) / 2

    # one shared ripple: each image's arrow nudges a beat after the previous
    # one, so a row of buttons reads like a signal passing left to right
    delay = 1.2 + index * 0.14
    doc.css(
        "@keyframes nudge{0%,84%,100%{transform:translate(0,0)}90%{transform:translate(var(--nx),var(--ny))}}",
        f".nd{{animation:nudge 6s {EASE_IN_OUT} infinite;animation-delay:{delay:.2f}s}}",
    )
    gid = _hgrad(doc, h / 2, w - h / 2, [(0, "#fff", 0), (.5, "#fff", .2), (1, "#fff", 0)])
    out = [
        f'<rect x=".5" y=".5" width="{n(w - 1)}" height="{h - 1}" rx="{n(h / 2 - .5)}" '
        f'fill="{BG_1}" stroke="{LINE_2}"/>',
        f'<path d="M{n(h / 2)} 1.5H{n(w - h / 2)}" stroke="url(#{gid})"/>',
    ]
    x = pad_l + (w - raw) / 2  # split the rounding slack between both ends
    if kind == "site":
        out.append(
            f'<circle cx="{n(x + 3.5)}" cy="{n(cy)}" r="3.5" fill="{OK}">'
            '<animate attributeName="opacity" values="1;.3;1" dur="2.4s" repeatCount="indefinite"/></circle>'
        )
        x += lead
    out.append(doc.text(x, ty, label, face=BTN_FACE, size=BTN_SIZE, fill=TEXT_1))
    ax = x + tw + gap
    if kind == "page":
        out.append(_arrow_r(ax, cy, size=aw, cls="nd", style="--nx:3px;--ny:0px"))
    else:
        out.append(_arrow_ne(ax + aw / 2, cy, size=aw - 1, cls="nd", style="--nx:2px;--ny:-2px"))
    doc.add(*out)
    return doc.render()


# ---------------------------------------------------------------------------
# contact panel
# ---------------------------------------------------------------------------
CARDS = [
    {
        "head": "Hiring?",
        "body": "Final-year B.Tech\u00a0CSE-AI at MAIT; expected graduation June\u00a02027. "
                "Open to full-time roles and internships.",
        "eyebrow": "Leads to",
        "rows": [
            ("arrow", "Résumé", "PDF · 144 KB"),
            ("arrow", "Just the facts", "/facts"),
            ("ne", "LinkedIn", "Profile"),
        ],
    },
    {
        "head": "Have a project?",
        "body": "Open to a small amount of freelance work: AI features, internal tools and web apps "
                "for small teams.",
        "eyebrow": "Tell me",
        "rows": [
            ("01", "What you’re building", ""),
            ("02", "Who it’s for", ""),
            ("03", "When you need it", ""),
        ],
    },
    {
        "head": "Talk shop",
        "body": "Some of my work is private or client-owned. Happy to walk through it in a conversation.",
        "eyebrow": "Leads to",
        "rows": [
            ("ne", "GitHub", "@Yuvii2109"),
            ("ne", "LeetCode", "Knight badge"),
            ("arrow", "Colophon", "/colophon"),
        ],
    },
]


def _field(doc: Doc, H: float) -> str:
    rnd = seeded(707)
    pitch = 18
    doc.defs(
        f'<pattern id="grid" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".95" fill="{TEXT_4}" fill-opacity=".55"/></pattern>'
        '<radialGradient id="fade" cx=".5" cy=".32" r=".7">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".95"/>'
        '<stop offset=".6" stop-color="#fff" stop-opacity=".45"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{n(H)}" fill="url(#fade)"/></mask>'
        f'<radialGradient id="warm" cx=".5" cy=".38" r=".62">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".2"/>'
        f'<stop offset=".5" stop-color="#7a3d12" stop-opacity=".08"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="warm2" cx=".5" cy="1.08" r=".7">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".16"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2.2"/></filter>'
    )
    doc.css(
        "@keyframes tw{0%,100%{opacity:0}45%{opacity:0}55%{opacity:1}70%{opacity:.15}}",
        "@keyframes drift{0%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}100%{transform:translate(0,0)}}",
        "@keyframes flick{0%,100%{opacity:.35}50%{opacity:1}}",
        ".tw{animation:tw var(--d) ease-in-out infinite;animation-delay:var(--o);opacity:0}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d)/3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
    )
    out = [
        f'<rect width="{W}" height="{n(H)}" fill="url(#warm)"/>',
        f'<rect width="{W}" height="{n(H)}" fill="url(#warm2)"/>',
        f'<rect width="{W}" height="{n(H)}" fill="url(#grid)" mask="url(#fieldmask)"/>',
    ]
    cols, rows = int(W / pitch), int(300 / pitch)

    def busy(x: float, y: float) -> bool:
        return 170 < x < 730 and 70 < y < 300

    sparks = []
    while len(sparks) < 26:
        gx, gy = int(rnd() * cols), int(rnd() * rows)
        x, y = gx * pitch + pitch / 2, gy * pitch + pitch / 2
        if busy(x, y) or y < 70:
            continue
        sparks.append((x, y))
    for x, y in sparks:
        d = 4 + rnd() * 5
        o = -rnd() * d
        out.append(
            f'<circle class="tw" style="--d:{d:.2f}s;--o:{o:.2f}s" cx="{n(x)}" cy="{n(y)}" r="1.6" fill="{EMBER}"/>'
        )
    for x, y, r, dx, dy, d in [
        (84, 124, 4.5, 14, 10, 21), (826, 112, 5.5, -10, 10, 19), (210, 262, 3.5, 12, -8, 23),
        (700, 276, 4, -10, -8, 18), (452, 26, 3, 10, 6, 24),
    ]:
        o = -rnd() * d
        out.append(
            f'<g class="orb" style="--d:{d}s;--o:{o:.2f}s;--dx:{dx}px;--dy:{dy}px">'
            f'<circle cx="{x}" cy="{y}" r="{r * 2.6:.1f}" fill="url(#spark)" opacity=".55" filter="url(#soft)"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .45:.1f}" fill="{EMBER_HI}" opacity=".7"/></g>'
        )
    return "".join(out)


def _header(doc: Doc) -> str:
    y = 46
    out = [brand.mark(M, y - 18, 24)]
    out.append(doc.text(M + 32, y, "Yuvraj Sachdeva", face="sans-500", size=15.5, fill=TEXT_1, ls=-0.2))
    sz = 11
    parts = [
        {"text": "OPEN TO  ", "face": "mono-700", "size": sz, "fill": OK, "ls": track(sz, .14)},
        {"text": "FULL-TIME · INTERNSHIPS · FREELANCE", "face": "mono-400", "size": sz, "fill": TEXT_2,
         "ls": track(sz, .12)},
    ]
    # Chrome adds letter-spacing after the last glyph too, so push the anchor
    # out by one tracking step: the ink then ends on the cards' right edge.
    rx = W - M + track(sz, .12) + .6
    tw = width("OPEN TO  ", "mono-700", sz, track(sz, .14)) + track(sz, .14) + width(
        "FULL-TIME · INTERNSHIPS · FREELANCE", "mono-400", sz, track(sz, .12)) + track(sz, .12)
    out.append(doc.runs(rx, y, parts, anchor="end"))
    out.append(
        f'<circle cx="{n(rx - tw - 12)}" cy="{n(y - 4)}" r="3" fill="{OK}">'
        '<animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
    )
    return "".join(out)


def _headline(doc: Doc, y: float) -> str:
    """The finale's one big line: silver Mona Sans 650 plus the Fraunces accent,
    the hero's light band sweeping across it and an ember underline drawing in
    under "built" (the same move as "build it." in the hero)."""
    a_txt, b_txt = "What do you want ", "built?"
    a_face, a_size, a_ls = "sans-650", HEAD_SIZE, -HEAD_SIZE * 0.022
    b_face, b_size = "serif-italic", HEAD_SIZE * 1.1
    aw = width(a_txt, a_face, a_size, a_ls) + a_ls  # Chrome tracks the trailing space too
    bw = width(b_txt, b_face, b_size)
    kern = 1  # the italic b leans in; a hair of space keeps the word gap even
    x0 = CX - (aw + kern + bw) / 2
    bx = x0 + aw + kern
    x1 = bx + bw
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".55" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
        # the hero's glint: a narrow warm band crossing the line every few seconds.
        # Its resting place is left of the text, so a frozen frame shows plain type.
        f'<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="{n(x0 - 230)}" y1="0" '
        f'x2="{n(x0 - 50)}" y2="56">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{EMBER_HI}" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" '
        f'values="0 0;0 0;{n(x1 - x0 + 300)} 0;{n(x1 - x0 + 300)} 0" keyTimes="0;.6;.84;1" dur="9s" '
        'begin="2.4s" repeatCount="indefinite"/></linearGradient>'
    )
    out = [
        doc.text(x0, y, a_txt, face=a_face, size=a_size, fill="url(#silver)", ls=a_ls),
        doc.text(bx, y, b_txt, face=b_face, size=b_size, fill=TEXT_1),
        doc.text(x0, y, a_txt, face=a_face, size=a_size, fill="url(#shine)", ls=a_ls),
        doc.text(bx, y, b_txt, face=b_face, size=b_size, fill="url(#shine)"),
    ]
    ux0 = bx + 3
    ux1 = bx + width("built", b_face, b_size) - 2
    length = ux1 - ux0 + 8
    out.append(
        f'<path d="M{n(ux0)} {n(y + 13)}C{n(ux0 + (ux1 - ux0) * .35)} {n(y + 9)} '
        f'{n(ux0 + (ux1 - ux0) * .7)} {n(y + 10)} {n(ux1)} {n(y + 10.5)}" '
        f'stroke="{EMBER}" stroke-width="2.6" stroke-linecap="round" stroke-dasharray="{n(length)}" '
        f'stroke-dashoffset="0" opacity=".9">'
        f'<animate attributeName="stroke-dashoffset" values="{n(length)};{n(length)};0" '
        f'keyTimes="0;.45;1" dur="1.6s" begin="0s" fill="freeze" '
        f'calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1"/></path>'
    )
    return "".join(out)


def _cta(doc: Doc, y: float) -> tuple[str, float]:
    """The ember primary action. Returns (svg, bottom y)."""
    label = "Start a conversation"
    face, size = "sans-650", 18
    h = 54
    tw = width(label, face, size)
    aw, gap, pad = 13, 12, 30
    w = pad + tw + gap + aw + pad
    x = CX - w / 2
    ty = y + h / 2 + _cap(face, size) / 2
    doc.defs(
        f'<radialGradient id="halo" cx=".5" cy=".5" r=".5">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".5"/>'
        f'<stop offset=".45" stop-color="{EMBER}" stop-opacity=".14"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="btnfill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{EMBER_HI}"/><stop offset=".5" stop-color="{EMBER}"/>'
        f'<stop offset="1" stop-color="{EMBER}"/></linearGradient>'
    )
    doc.css(
        "@keyframes breathe{0%,100%{opacity:.55;transform:scale(.92)}50%{opacity:1;transform:scale(1.04)}}",
        ".halo{transform-box:fill-box;transform-origin:center;animation:breathe 4.8s ease-in-out infinite}",
        "@keyframes go{0%,70%,100%{transform:translateX(0)}80%{transform:translateX(4px)}}",
        f".go{{animation:go 4.8s {EASE_IN_OUT} infinite}}",
    )
    hi = _hgrad(doc, x + R_CONTROL, x + w - R_CONTROL, [(0, "#fff", 0), (.5, "#fff", .6), (1, "#fff", 0)])
    out = [
        f'<ellipse class="halo" cx="{n(CX)}" cy="{n(y + h / 2)}" rx="{n(w * .95)}" ry="{n(h * 1.5)}" fill="url(#halo)"/>',
        f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{h}" rx="{R_CONTROL}" fill="url(#btnfill)"/>',
        f'<path d="M{n(x + R_CONTROL)} {n(y + 1)}H{n(x + w - R_CONTROL)}" stroke="url(#{hi})"/>',
        doc.text(x + pad, ty, label, face=face, size=size, fill=ON_EMBER),
        _arrow_r(x + pad + tw + gap, y + h / 2, size=aw, color=ON_EMBER, sw=2, cls="go"),
    ]
    return "".join(out), y + h


def _card(doc: Doc, x: float, y: float, w: float, h: float, spec: dict, rows_y: float) -> str:
    pad = CARD_PAD
    out = [_surface(doc, x, y, w, h)]
    hy = y + 42
    out.append(doc.text(x + pad, hy, spec["head"], face="sans-650", size=21, fill=TEXT_1, ls=-0.2))
    for i, line in enumerate(_wrap_lines(spec["body"], w - pad * 2)):
        out.append(doc.text(x + pad, y + 72 + i * 22.5, line.replace("\u00a0", " "), size=15, fill=TEXT_2))
    # eyebrow + rows, aligned across all three cards
    out.append(doc.text(x + pad, rows_y - 12, spec["eyebrow"].upper(), face="mono-400", size=11,
                        fill=TEXT_3, ls=track(11, .16)))
    row_h = 36
    for i, (mark, label, hint) in enumerate(spec["rows"]):
        ry = rows_y + i * row_h
        out.append(f'<path d="M{n(x + pad)} {n(ry + .5)}H{n(x + w - pad)}" stroke="{LINE_1}"/>')
        cy = ry + row_h / 2
        ty = cy + _cap("sans-500", 15) / 2
        if mark == "arrow":
            out.append(_arrow_r(x + pad, cy, size=10, sw=1.5))
            lab_fill, lab_face = TEXT_1, "sans-500"
        elif mark == "ne":
            out.append(_arrow_ne(x + pad + 4.5, cy, size=8, sw=1.5))
            lab_fill, lab_face = TEXT_1, "sans-500"
        else:
            out.append(doc.text(x + pad, cy + _cap("mono-700", 11) / 2, mark, face="mono-700", size=11,
                                fill=EMBER, ls=.6))
            lab_fill, lab_face = TEXT_2, "sans-400"
        out.append(doc.text(x + pad + 22, ty, label, face=lab_face, size=15, fill=lab_fill))
        if hint:
            out.append(doc.text(x + w - pad + track(11, .1), cy + _cap("mono-400", 11) / 2, hint.upper(),
                                face="mono-400", size=11, fill=TEXT_3, ls=track(11, .1), anchor="end"))
    return "".join(out)


def contact() -> str:
    gap = 14
    cw = (W - 2 * M - 2 * gap) / 3
    pad = CARD_PAD
    # measure the card bodies so every card shares one rows baseline
    body_lines = max(len(_wrap_lines(c["body"], cw - pad * 2)) for c in CARDS)
    card_y = 338
    rows_y = card_y + 72 + (body_lines - 1) * 22.5 + 46
    card_h = rows_y - card_y + 3 * 36 + 14  # bottom margin matches the heading's top margin
    H = math.ceil(card_y + card_h + 64)

    doc = Doc(
        W, H,
        "What do you want built? Start a conversation with Yuvraj Sachdeva",
        "Contact panel. A role to fill, a project in mind or a question about my work: write and I'll reply. "
        "Hiring? Résumé (PDF, 144 KB), Just the facts and LinkedIn. Have a project? Open to a small amount of "
        "freelance work: AI features, internal tools and web apps for small teams. Talk shop: GitHub, LeetCode "
        "and the colophon. The button opens the contact form on yuvraj-sachdeva.is-a.dev; replies go straight "
        "to my inbox.",
    )
    FW, FH = W - 2 * FX, H - 2 * FY
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{n(FH)}" rx="20"/></clipPath>')
    out = [
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{n(FH)}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">', _field(doc, H), "</g>",
        _header(doc),
        _headline(doc, 146),
    ]
    sub = "A role to fill, a project in mind or a question about my work: write and I’ll reply."
    out.append(doc.text(CX, 196, sub, face="sans-400", size=17.5, fill=TEXT_2, anchor="middle"))
    cta, cta_bottom = _cta(doc, 222)
    out.append(cta)
    note = "Replies go straight to my inbox."
    nsz = 14
    nw = width(note, "sans-400", nsz)
    ny = cta_bottom + 30
    out.append(_check(CX - nw / 2 - 9, ny - 4.5, size=9))
    out.append(doc.text(CX + 7, ny, note, face="sans-400", size=nsz, fill=TEXT_3, anchor="middle"))

    for i, spec in enumerate(CARDS):
        out.append(_card(doc, M + i * (cw + gap), card_y, cw, card_h, spec, rows_y))

    # bottom strip: two signals run in and point down at the real buttons
    by = H - 31
    hint = "THE LINKS ARE RIGHT BELOW"
    hsz = 11
    hls = track(hsz, .16)
    hw = width(hint, "mono-400", hsz, hls)
    mid = by - _cap("mono-400", hsz) / 2
    doc.css(
        "@keyframes bob{0%,60%,100%{transform:translateY(0)}69%{transform:translateY(3px)}}",
        ".bob{animation:bob 6s cubic-bezier(.45,0,.55,1) infinite;animation-delay:1.4s}",
    )
    out.append(doc.text(CX + hls / 2, by, hint, face="mono-400", size=hsz, fill=TEXT_2, ls=hls, anchor="middle"))
    ax_l, ax_r = CX - hw / 2 - 18, CX + hw / 2 + 18
    out.append(f'<g class="bob">{_arrow_d(ax_l, mid - 6, size=11)}{_arrow_d(ax_r, mid - 6, size=11)}</g>')
    out.append(_converge(doc, mid, M + 8, ax_l - 18, ax_r + 18, W - M - 8, strength=.6))
    out.append(f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{n(FH - 1)}" rx="19.5" stroke="{LINE_1}"/>')
    doc.add(*out)
    return doc.render()


def _wrap_lines(text: str, max_w: float, face: str = "sans-400", size: float = 15) -> list[str]:
    """Like kit.wrap, but only breaks at plain spaces, so U+00A0 keeps
    "B.Tech CSE-AI" and "June 2027" together (str.split() treats NBSP as a break)."""
    lines: list[str] = []
    cur = ""
    for w in text.split(" "):
        trial = f"{cur} {w}" if cur else w
        if cur and width(trial, face, size) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# footer
# ---------------------------------------------------------------------------
def footer() -> str:
    H = 120
    doc = Doc(
        W, H,
        "Rules first. Model last. Proof always.",
        "Footer: the Y monogram and the principle Rules first, model last, proof always. "
        "Built like the portfolio: spec, tests, then ship.",
    )
    FW, FH = W - 2 * FX, H - 2 * FY
    doc.defs(
        f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{FH}" rx="16"/></clipPath>',
        f'<pattern id="grid" width="18" height="18" patternUnits="userSpaceOnUse">'
        f'<circle cx="9" cy="9" r=".9" fill="{TEXT_4}" fill-opacity=".45"/></pattern>',
        '<radialGradient id="fade" cx=".5" cy=".5" r=".6">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".8"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>',
        f'<mask id="fm"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>',
        f'<radialGradient id="warm" cx=".5" cy="0" r=".55">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".12"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="mglow"><stop offset="0" stop-color="{EMBER}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>',
    )
    doc.css(
        "@keyframes land{0%,60%,100%{opacity:0}72%{opacity:1}}",
        ".land{animation:land 6s ease-in-out infinite;animation-delay:1.4s}",
    )
    my = 33
    ms = 26
    out = [
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{FH}" rx="16" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">',
        f'<rect width="{W}" height="{H}" fill="url(#warm)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#fm)"/>',
        "</g>",
        f'<circle class="land" cx="{CX}" cy="{my}" r="34" fill="url(#mglow)" opacity="0"/>',
        _converge(doc, my, CX - 320, CX - 30, CX + 30, CX + 320),
        brand.mark(CX - ms / 2, my - ms / 2, ms),
    ]
    sz = 12.5
    right = [("RULES FIRST", TEXT_3), (" / ", EMBER), ("MODEL LAST", TEXT_3), (" / ", EMBER),
             ("PROOF ALWAYS", TEXT_1)]
    out.append(doc.runs(CX, 72, [
        {"text": t, "face": "mono-700" if c == TEXT_1 else "mono-400", "size": sz, "fill": c,
         "ls": track(sz, .14)}
        for t, c in right
    ], anchor="middle"))
    out.append(doc.text(CX, 97, "Built like the portfolio: spec, tests, then ship.", face="sans-400", size=15,
                        fill=TEXT_3, anchor="middle"))
    out.append(f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{FH - 1}" rx="15.5" stroke="{LINE_1}"/>')
    doc.add(*out)
    return doc.render()


def build() -> dict[str, str]:
    files = {"contact.svg": contact(), "footer.svg": footer()}
    for i, (fname, label, kind, title, desc) in enumerate(BUTTONS):
        files[fname] = link_button(label, kind, title, desc, index=i)
    return files
