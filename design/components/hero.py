"""Hero banner + the three CTA buttons under it.

Mirrors the portfolio hero: a dark dot field with drifting ember signals,
the silver display name, "You want it. I'll build it." (the italic half types
itself in), the OPEN TO chips and the mono credentials line.
"""

from __future__ import annotations

import brand
import fonts
from kit import (
    BG_0, EMBER, EMBER_HI, FULL_W, GUTTER, LINE_1, OK, TEXT_1, TEXT_2, TEXT_3, TEXT_4,
    Doc, button, chip, chip_width, n, paragraph, seeded, track, width,
)

W, H = FULL_W, 500
FX, FY, FW, FH = GUTTER, GUTTER, W - 2 * GUTTER, H - 2 * GUTTER
CX = W / 2


def _field(doc: Doc) -> str:
    """Dot grid, faded at the edges, with twinkling and drifting ember signals."""
    rnd = seeded(2109)
    pitch = 18
    doc.defs(
        f'<pattern id="grid" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<circle cx="{pitch / 2}" cy="{pitch / 2}" r=".95" fill="{TEXT_4}" fill-opacity=".55"/></pattern>'
        '<radialGradient id="fade" cx=".5" cy=".46" r=".62">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".95"/>'
        '<stop offset=".55" stop-color="#fff" stop-opacity=".55"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
        # warm ambient light, like the portfolio's brown-black backdrop
        f'<radialGradient id="warm" cx=".5" cy="1.05" r=".75">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".16"/>'
        f'<stop offset=".45" stop-color="#7a3d12" stop-opacity=".07"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="warm2" cx=".86" cy="-.08" r=".5">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".09"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2.2"/></filter>'
    )
    doc.css(
        "@keyframes tw{0%,100%{opacity:0}45%{opacity:0}55%{opacity:1}70%{opacity:.15}}",
        "@keyframes clear{0%,62%{opacity:0;transform:scale(.2)}66%{opacity:1}100%{opacity:0;transform:scale(2.6)}}",
        "@keyframes drift{0%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}100%{transform:translate(0,0)}}",
        "@keyframes flick{0%,100%{opacity:.35}50%{opacity:1}}",
        ".tw{animation:tw var(--d) ease-in-out infinite;animation-delay:var(--o);opacity:0}",
        ".clr{transform-box:fill-box;transform-origin:center;animation:clear var(--d) ease-out infinite;"
        "animation-delay:var(--o);opacity:0}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d)/3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
    )
    out = [
        f'<rect width="{W}" height="{H}" fill="url(#warm)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#warm2)"/>',
        f'<rect width="{W}" height="{H}" fill="url(#grid)" mask="url(#fieldmask)"/>',
    ]
    cols, rows = int(W / pitch), int(H / pitch)
    # keep the type block (name/tagline) mostly clear of sparks
    def busy(x: float, y: float) -> bool:
        return 150 < x < 750 and 120 < y < 400

    sparks = []
    while len(sparks) < 46:
        gx, gy = 1 + int(rnd() * (cols - 2)), 1 + int(rnd() * (rows - 2))  # stay off the frame edge
        x, y = gx * pitch + pitch / 2, gy * pitch + pitch / 2
        if busy(x, y) and rnd() < 0.8:
            continue
        sparks.append((x, y))
    for i, (x, y) in enumerate(sparks):
        d = 4 + rnd() * 5
        o = -rnd() * d
        out.append(
            f'<circle class="tw" style="--d:{d:.2f}s;--o:{o:.2f}s" cx="{n(x)}" cy="{n(y)}" r="1.6" fill="{EMBER}"/>'
        )
        if i % 9 == 4:  # a few signals "clear" the threshold -> green ring
            out.append(
                f'<circle class="clr" style="--d:{d:.2f}s;--o:{o:.2f}s" cx="{n(x)}" cy="{n(y)}" r="4" '
                f'stroke="{OK}" stroke-width="1"/>'
            )
    # drifting bokeh embers (the portfolio's out-of-focus sparks)
    for x, y, r, dx, dy, d in [
        (300, 46, 5, 18, 10, 19), (512, 106, 3.5, -14, 12, 23), (622, 30, 6, 10, -8, 17),
        (140, 300, 4, 16, -12, 21), (812, 220, 4.5, -12, 14, 25), (505, 470, 7, 8, -10, 18),
        (735, 410, 3, -10, -12, 22), (60, 120, 3, 12, 8, 20),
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
    out = [brand.mark(34, y - 18, 24)]
    out.append(doc.text(66, y, "Yuvraj Sachdeva", face="sans-500", size=15.5, fill=TEXT_1, ls=-0.2))
    url = "yuvraj-sachdeva.is-a.dev"
    uw = width(url, "mono-400", 11.5, track(11.5, 0.04))
    rx = W - 36
    out.append(doc.text(rx - 18, y, url, face="mono-400", size=11.5, fill=TEXT_3, ls=track(11.5, 0.04), anchor="end"))
    # little north-east arrow drawn as a path (the mono cut has no arrow glyphs)
    ax, ay = rx - 9, y - 4.5
    out.append(
        f'<path d="M{n(ax - 4)} {n(ay + 4)}L{n(ax + 4)} {n(ay - 4)}M{n(ax - 2)} {n(ay - 4)}H{n(ax + 4)}V{n(ay + 2)}" '
        f'stroke="{EMBER}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    # live dot, like a "status: online" pip, ahead of the URL
    out.append(
        f'<circle cx="{n(rx - 18 - uw - 12)}" cy="{n(y - 4)}" r="3" fill="{OK}">'
        '<animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
    )
    return "".join(out)


def _name(doc: Doc) -> str:
    size, ls = 96, -96 * 0.042
    y = 196
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".55" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
        # a narrow light band that sweeps across the name every few seconds
        '<linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="-260" y1="0" x2="-60" y2="60">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{EMBER_HI}" stop-opacity=".85"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        '<animateTransform attributeName="gradientTransform" type="translate" '
        'values="0 0;0 0;1240 0;1240 0" keyTimes="0;.55;.8;1" dur="7s" begin="1.6s" repeatCount="indefinite"/>'
        "</linearGradient>"
    )
    name = "Yuvraj Sachdeva"
    base = doc.text(CX, y, name, face="display-650", size=size, fill="url(#silver)", ls=ls, anchor="middle")
    glint = doc.text(CX, y, name, face="display-650", size=size, fill="url(#shine)", ls=ls, anchor="middle")
    return base + glint


def _tagline(doc: Doc) -> str:
    """'You want it. ' + italic 'I'll build it.' typed in one letter at a time."""
    y = 254
    a_txt, b_txt = "You want it. ", "I’ll build it."
    a_face, a_size = "sans-500", 31
    b_face, b_size = "serif-italic", 34
    aw = width(a_txt, a_face, a_size, -0.3)
    bw = width(b_txt, b_face, b_size)
    x0 = CX - (aw + bw) / 2
    bx = x0 + aw
    out = [doc.text(x0, y, a_txt, face=a_face, size=a_size, fill=TEXT_1, ls=-0.3)]

    # Discrete clip widths at every glyph boundary -> real per-letter typing.
    # Static attribute values are the FINISHED state, and every animation
    # begins at 0s holding the "before" frame. Renderers without SMIL (some
    # mobile clients, image caches) therefore show the complete line instead
    # of a blank gap.
    stops = [0.0] + [width(b_txt[: i + 1], b_face, b_size) for i in range(len(b_txt))]
    stops[-1] += 6  # include the italic overhang of the final glyph
    step = 0.085
    start = 0.9
    total = start + step * (len(stops) - 1)
    key_t = ";".join(["0"] + [n((start + i * step) / total) for i in range(len(stops))])
    widths = ";".join(["0"] + [n(s + 2) for s in stops])
    doc.defs(
        f'<clipPath id="type"><rect x="{n(bx - 2)}" y="{n(y - 40)}" width="{n(stops[-1] + 2)}" height="56">'
        f'<animate attributeName="width" values="{widths}" keyTimes="{key_t}" calcMode="discrete" '
        f'dur="{total:.3f}s" begin="0s" fill="freeze"/></rect></clipPath>'
    )
    out.append(
        f'<g clip-path="url(#type)">'
        + doc.text(bx, y, b_txt, face=b_face, size=b_size, fill=TEXT_1)
        + "</g>"
    )
    # caret follows the typing, then keeps blinking at the end
    carets = ";".join([n(bx + 3)] + [n(bx + s + 3) for s in stops])
    doc.css(
        "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}",
        ".caret{animation:blink 1.05s steps(1) infinite}",
    )
    out.append(
        f'<rect class="caret" x="{n(bx + stops[-1] + 3)}" y="{n(y - 27)}" width="2.2" height="33" rx="1" fill="{EMBER}">'
        f'<animate attributeName="x" values="{carets}" keyTimes="{key_t}" calcMode="discrete" '
        f'dur="{total:.3f}s" begin="0s" fill="freeze"/></rect>'
    )
    # ember underline draws in once "build it." is typed
    ux0 = bx + width("I’ll ", b_face, b_size) - 2
    ux1 = bx + bw - 4
    length = ux1 - ux0 + 8
    draw_at = (total + 0.15) / (total + 0.85)
    out.append(
        f'<path d="M{n(ux0)} {n(y + 10)}C{n(ux0 + (ux1 - ux0) * .35)} {n(y + 6.5)} {n(ux0 + (ux1 - ux0) * .7)} {n(y + 7.5)} {n(ux1)} {n(y + 8)}" '
        f'stroke="{EMBER}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="{n(length)}" '
        f'stroke-dashoffset="0" opacity=".9">'
        f'<animate attributeName="stroke-dashoffset" values="{n(length)};{n(length)};0" '
        f'keyTimes="0;{n(draw_at)};1" dur="{total + 0.85:.2f}s" begin="0s" fill="freeze" '
        f'calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1"/></path>'
    )
    return "".join(out)


def _body(doc: Doc) -> str:
    out = []
    text = (
        "Full-stack and AI engineer in Delhi. I build websites, apps and PWAs, "
        "try out new ideas and play around with AI."
    )
    svg, _ = paragraph(doc, CX, 306, text, max_w=500, size=18, line_h=28, fill=TEXT_2, anchor="middle")
    out.append(svg)

    # OPEN TO  [FULL-TIME] [INTERNSHIPS] [FREELANCE]
    labels = ["Full-time", "Internships", "Freelance"]
    lead = "OPEN TO"
    lsz = 11.5
    lead_w = width(lead, "mono-700", lsz, track(lsz, 0.16))
    chips_w = sum(chip_width(lab, size=11.5, pad=10, em=0.12) for lab in labels) + 8 * (len(labels) - 1)
    total = lead_w + 14 + chips_w
    x = CX - total / 2
    cy = 362
    h = 30
    _, _, cap = fonts.metrics("mono-700", lsz)
    out.append(doc.text(x, cy + h / 2 + cap / 2, lead, face="mono-700", size=lsz, fill=OK, ls=track(lsz, 0.16)))
    x += lead_w + 14
    for lab in labels:
        svg, w = chip(doc, x, cy, lab, variant="ok", size=11.5, h=h, pad=10, em=0.12)
        out.append(svg)
        x += w + 8

    creds = "Final-year B.Tech CSE-AI at MAIT  ·  Software, Payoneer WFM  ·  Delhi"
    out.append(doc.text(CX, 436, creds, face="mono-400", size=12.5, fill=TEXT_2, ls=0.5, anchor="middle"))
    return "".join(out)


def _footer(doc: Doc) -> str:
    y = H - 26
    out = [f'<path d="M{FX + 24} {y - 22}H{FX + FW - 24}" stroke="{LINE_1}"/>']
    out.append(
        doc.runs(32, y, [
            {"text": "FIELD  ", "face": "mono-700", "size": 10.5, "fill": TEXT_1, "ls": 1.4},
            {"text": "2,520 signals · 19 cleared · ", "face": "mono-400", "size": 10.5, "fill": TEXT_3, "ls": .6},
            {"text": "τ", "face": "serif-italic", "size": 12, "fill": TEXT_3},
            {"text": " 0.71 · acted on 0.8%", "face": "mono-400", "size": 10.5, "fill": TEXT_3, "ls": .6},
        ])
    )
    right = [("RULES FIRST", TEXT_3), (" / ", EMBER), ("MODEL LAST", TEXT_3), (" / ", EMBER), ("PROOF ALWAYS", TEXT_1)]
    out.append(
        doc.runs(W - 32, y, [
            {"text": t, "face": "mono-700" if c == TEXT_1 else "mono-400", "size": 10.5, "fill": c, "ls": 1.4}
            for t, c in right
        ], anchor="end")
    )
    return "".join(out)


def hero() -> str:
    doc = Doc(
        W, H,
        "Yuvraj Sachdeva — You want it. I'll build it.",
        "Full-stack and AI engineer in Delhi. Open to full-time roles, internships and freelance work. "
        "Final-year B.Tech CSE-AI at MAIT; software at Payoneer Workforce Management.",
    )
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{FH}" rx="20"/></clipPath>')
    doc.add(
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{FH}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">',
        _field(doc),
        "</g>",
        _header(doc),
        _name(doc),
        _tagline(doc),
        _body(doc),
        _footer(doc),
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{FH - 1}" rx="19.5" stroke="{LINE_1}"/>',
    )
    return doc.render()


def _cta(label: str, variant: str, title: str, *, light: bool = False) -> str:
    """Standalone button image (each needs its own <a> in the README).
    `light` re-inks the bare text link for GitHub's light theme."""
    size = 17 if variant != "link" else 16.5
    ghost_pad = 20  # the link sits on a dark ghost pill so it reads on GitHub's light theme too
    bw = width(label, "sans-650" if variant != "link" else "sans-500", size) + (52 if variant != "link" else ghost_pad * 2)
    w = bw + 2
    h = 52
    doc = Doc(w, h, title, f"{label} button")
    if variant == "link":
        svg, _ = button(doc, 1 + ghost_pad, 1, label, variant=variant, size=size, h=h - 2)
        svg = f'<rect x="1" y="1" width="{n(bw)}" height="{h - 2}" rx="8" fill="{BG_0}"/>' + svg
    else:
        svg, _ = button(doc, 1, 1, label, variant=variant, size=size, h=h - 2)
    if light:
        svg = svg.replace(f'fill="{TEXT_1}"', 'fill="#1f2328"').replace(f'stroke="{TEXT_2}"', 'stroke="#59636e"')
    if variant == "primary":
        doc.defs(
            f'<radialGradient id="halo" cx=".5" cy="1" r=".9"><stop offset="0" stop-color="{EMBER_HI}" stop-opacity=".55"/>'
            f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        )
        doc.css(
            "@keyframes pulse{0%,100%{opacity:0}50%{opacity:.9}}",
            ".halo{animation:pulse 3.2s ease-in-out infinite}",
        )
        svg += f'<rect class="halo" x="1" y="1" width="{n(bw)}" height="{h - 2}" rx="8" fill="url(#halo)"/>'
        # re-draw label on top of the halo
        _, _, cap = fonts.metrics("sans-650", size)
        svg += doc.text(1 + bw / 2, 1 + (h - 2) / 2 + cap / 2, label, face="sans-650", size=size,
                        fill="#180f09", anchor="middle")
    doc.add(svg)
    return doc.render()


def build() -> dict[str, str]:
    return {
        "hero.svg": hero(),
        "cta-work.svg": _cta("See my work", "primary", "See my work"),
        "cta-contact.svg": _cta("Contact me", "outline", "Contact me"),
        "cta-resume.svg": _cta("Résumé (PDF, 144 KB)", "link", "Download résumé (PDF)"),
    }
