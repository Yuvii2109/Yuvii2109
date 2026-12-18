"""Contribution activity: the last three months as a log, in the portfolio's language.

Replaces GitHub's plain "Contribution activity" list with a 900-wide panel:
a horizontal month rail (newest month first, like `git log`), one column per
month with that month's day-by-day strip read off the contribution calendar
(quiet days are dots of the site's field, active days rise as ember bars) and
the month's total under it ("6 CONTRIBUTIONS"), then a vertical sub-rail
carrying the month's entries:

  Created N commits / IN M REPOSITORIES   per-repo rows: name, count, ember bar
  Opened N pull requests
  Opened N issues
  Created N repositories                  per-repo rows: name, LANGUAGE · DATE
  +N contributions / IN PRIVATE REPOSITORIES   (quiet; counted, never named)

Everything on screen comes from `s["activity"]` and `s["weeks"]`. Busy months
are fitted into the height budget by showing the top rows and a "+N MORE" line.

Motion is CSS only (it runs inside GitHub's <img>): the rails draw, the day
strips rise, entries fade in down each rail, bars grow. The static frame
(no animation at all) is the finished picture.
"""

from __future__ import annotations

import calendar
from datetime import date

import brand
import fonts
from kit import (
    BG_0, BG_1, EASE_OUT, EMBER, EMBER_DEEP, EMBER_HI, FULL_W, GUTTER, HEADING, LINE_1, LINE_2, OK,
    TEXT_1, TEXT_2, TEXT_3, TEXT_4, Doc, n, track, width,
)

W = FULL_W
FX = FY = GUTTER
FW = W - 2 * GUTTER

L, R = 40.0, 860.0  # content edges (match the pulse card above it)
GAP = 26.0  # between month columns
COLW = (R - L - 2 * GAP) / 3
NODE = 10.0  # sub-rail x offset inside a column
IND = 30.0  # entry text x offset inside a column
CW = COLW - IND  # entry content width

MONO, MONO_B = "mono-400", "mono-700"
LBL = 10.5
CAPTION = "#7d8089"  # quieter than TEXT_3, still legible (as in pulse.py)
LEVELS = ["#17191e", "#4a2a12", "#8a4a1c", "#c9752e", "#fda856"]  # pulse.py's ember ramp

# vertical rhythm (baselines / centres)
Y_HEAD = 40
Y_RAIL = 78
STRIP_H = 18
Y_STRIP = Y_RAIL + 16 + STRIP_H  # day bars stand on this line
Y_SUM = Y_STRIP + 21  # the month's total, read off the same calendar, under its strip
Y_E0 = Y_SUM + 29  # first entry title baseline
DOT = "#33363d"  # a quiet day: the site's dot field, not a dashed rule
H_MIN, H_MAX = 290, 560
FOOT = 74  # last entry bottom -> panel bottom (rule, stamp, gutter)

# entry metrics (relative to the entry's title baseline)
T_SIZE = 14.5
CAP_GAP = 18  # title -> caption baseline
ROW1 = 25  # title/caption -> first row baseline
C_ROW = 30  # commit row pitch (name + bar)
K_ROW = 38  # created-repo row pitch (name + mono caption)
MORE_H = 22  # "+N MORE" line
E_GAP = 24  # between entries
DESC = 6  # descent below the last baseline / bar

T_INTRO = 0.25


def _plural(v: int, one: str, many: str) -> str:
    return f"{v:,} {one if v == 1 else many}"


def _fit_ls(text: str, face: str, size: float, em: float, max_w: float) -> float:
    """Tracking (px) that lets `text` fit `max_w`, tightening in steps."""
    for e in (em, em * 0.75, em * 0.5, 0.03, 0.0):
        if width(text, face, size, track(size, e)) <= max_w:
            return track(size, e)
    return 0.0


def _ellipsize(text: str, face: str, size: float, max_w: float, ls: float = 0.0) -> str:
    if width(text, face, size, ls) <= max_w:
        return text
    while len(text) > 1 and width(text + "…", face, size, ls) > max_w:
        text = text[:-1]
    return text.rstrip("-_./ ") + "…"


def _mono(doc: Doc, x, y, text, *, fill=TEXT_3, size=LBL, em=0.14, anchor="start", max_w=None, face=MONO, cls=None):
    text = text.upper()
    ls = track(size, em) if max_w is None else _fit_ls(text, face, size, em, max_w)
    if max_w is not None and width(text, face, size, ls) > max_w:
        text = _ellipsize(text, face, size, max_w, ls)
    return doc.text(x, y, text, face=face, size=size, fill=fill, ls=ls, anchor=anchor, cls=cls)


# ---------------------------------------------------------------------------
# Icons (drawn as paths: the mono cut has no symbols), centred on (x, y)
# ---------------------------------------------------------------------------
def _icon(kind: str, x: float, y: float, c: str) -> str:
    s = f'stroke="{c}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "commits":
        return (f'<circle cx="{n(x)}" cy="{n(y)}" r="2.9" {s}/>'
                f'<path d="M{n(x - 6.2)} {n(y)}H{n(x - 2.9)}M{n(x + 2.9)} {n(y)}H{n(x + 6.2)}" {s}/>')
    if kind == "prs":
        return (f'<circle cx="{n(x - 3)}" cy="{n(y - 4.2)}" r="1.6" {s}/>'
                f'<circle cx="{n(x - 3)}" cy="{n(y + 4.2)}" r="1.6" {s}/>'
                f'<circle cx="{n(x + 3.4)}" cy="{n(y + 4.2)}" r="1.6" {s}/>'
                f'<path d="M{n(x - 3)} {n(y - 2.6)}V{n(y + 2.6)}" {s}/>'
                f'<path d="M{n(x + 3.4)} {n(y + 2.6)}V{n(y - 1.6)}Q{n(x + 3.4)} {n(y - 4.2)} {n(x + .8)} {n(y - 4.2)}H{n(x - .2)}" {s}/>'
                f'<path d="M{n(x + 1.4)} {n(y - 5.8)}L{n(x - .2)} {n(y - 4.2)}L{n(x + 1.4)} {n(y - 2.6)}" {s}/>')
    if kind == "issues":
        return (f'<circle cx="{n(x)}" cy="{n(y)}" r="5.4" {s}/>'
                f'<circle cx="{n(x)}" cy="{n(y)}" r="1.3" fill="{c}"/>')
    if kind == "created":
        return (f'<rect x="{n(x - 5)}" y="{n(y - 5)}" width="10" height="10" rx="2.4" {s}/>'
                f'<path d="M{n(x)} {n(y - 2.4)}V{n(y + 2.4)}M{n(x - 2.4)} {n(y)}H{n(x + 2.4)}" {s}/>')
    if kind == "private":
        return (f'<rect x="{n(x - 4.2)}" y="{n(y - 1)}" width="8.4" height="6.4" rx="1.4" {s}/>'
                f'<path d="M{n(x - 2.5)} {n(y - 1)}V{n(y - 3)}A2.5 2.5 0 0 1 {n(x + 2.5)} {n(y - 3)}V{n(y - 1)}" {s}/>')
    return ""


TINT = {"commits": EMBER, "prs": OK, "issues": OK, "created": HEADING, "private": TEXT_3}


# ---------------------------------------------------------------------------
# Data -> blocks
# ---------------------------------------------------------------------------
def _months(s: dict) -> list[dict]:
    """Three months, newest first. A snapshot without activity (schema 1) gets
    the three calendar months ending at s["updated"], marked as missing."""
    acts = list(s.get("activity") or [])[:3]
    if acts:
        out = []
        for a in acts:
            y, m = (int(v) for v in a["month"].split("-"))
            out.append({**a, "y": y, "m": m, "missing": False})
        return out
    y, m = s["updated"].year, s["updated"].month
    out = []
    for _ in range(3):
        out.append({"month": f"{y:04d}-{m:02d}", "y": y, "m": m, "commits": 0, "repos": [], "pull_requests": 0,
                    "issues": 0, "created": [], "private": 0, "missing": True})
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out


def _split(full: str) -> tuple[str, str]:
    owner, _, name = full.partition("/")
    return (owner, name) if name else ("", owner)


def _blocks(mo: dict) -> list[dict]:
    b: list[dict] = []
    if mo["repos"]:
        b.append({
            "kind": "commits",
            "title": [("Created ", "sans-500"), (f"{mo['commits']:,}", "sans-650"),
                      (" commit" if mo["commits"] == 1 else " commits", "sans-500")],
            "caption": "in " + _plural(len(mo["repos"]), "repository", "repositories"),
            "rows": mo["repos"], "show": len(mo["repos"]),
        })
    if mo["pull_requests"]:
        v = mo["pull_requests"]
        b.append({"kind": "prs", "title": [("Opened ", "sans-500"), (f"{v:,}", "sans-650"),
                                           (" pull request" if v == 1 else " pull requests", "sans-500")]})
    if mo["issues"]:
        v = mo["issues"]
        b.append({"kind": "issues", "title": [("Opened ", "sans-500"), (f"{v:,}", "sans-650"),
                                              (" issue" if v == 1 else " issues", "sans-500")]})
    if mo["created"]:
        v = len(mo["created"])
        b.append({"kind": "created", "title": [("Created ", "sans-500"), (f"{v:,}", "sans-650"),
                                               (" repository" if v == 1 else " repositories", "sans-500")],
                  "rows": mo["created"], "show": v})
    if mo["private"]:
        v = mo["private"]
        b.append({"kind": "private", "title": [(f"+{v:,}", "sans-650"),
                                               (" contribution" if v == 1 else " contributions", "sans-400")],
                  "caption": "in private repositories"})
    return b


def _row_pitch(b: dict) -> float:
    return C_ROW if b["kind"] == "commits" else K_ROW


def _height(b: dict) -> float:
    """Title baseline -> bottom of the entry's last element."""
    h = CAP_GAP if b.get("caption") else 0
    rows = b.get("rows")
    if rows:
        k = b["show"]
        h += ROW1 + (k - 1) * _row_pitch(b)
        h += 12 if b["kind"] == "commits" else 16  # bar under the name / caption line
        if k < len(rows):
            h += MORE_H
    return h + DESC


def _col_height(blocks: list[dict]) -> float:
    if not blocks:
        return 30
    return sum(_height(b) for b in blocks) + E_GAP * (len(blocks) - 1)


def _fit(cols: list[list[dict]], budget: float) -> None:
    """Show fewer rows (largest lists first) until every column fits `budget`."""
    for blocks in cols:
        while _col_height(blocks) > budget:
            cand = [b for b in blocks if b.get("rows") and b["show"] > 1]
            if not cand:
                break
            b = max(cand, key=lambda b: (b["show"] * _row_pitch(b), b["kind"] == "created"))
            b["show"] -= 1


# ---------------------------------------------------------------------------
# Render pieces
# ---------------------------------------------------------------------------
def _backdrop(doc: Doc, H: float, xs: list[float]) -> str:
    # the field steps aside behind each day strip: one of its rows falls on the
    # strip's own row of day dots, and the two merged into a ragged line
    holes = "".join(
        f'<rect x="{n(x + IND - 6)}" y="{Y_STRIP - STRIP_H - 5}" width="{n(CW + 12)}" height="{STRIP_H + 10}" '
        f'rx="4" fill="#000"/>' for x in xs
    )
    doc.defs(
        '<pattern id="field" width="20" height="20" patternUnits="userSpaceOnUse">'
        f'<circle cx="10" cy="10" r=".9" fill="{TEXT_4}" fill-opacity=".55"/></pattern>'
        '<radialGradient id="fieldfade" cx=".5" cy=".2" r=".8">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".7"/>'
        '<stop offset=".55" stop-color="#fff" stop-opacity=".25"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{n(H)}" fill="url(#fieldfade)"/>{holes}</mask>'
        '<radialGradient id="warm" cx=".08" cy="0" r=".55">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".13"/>'
        '<stop offset=".5" stop-color="#7a3d12" stop-opacity=".045"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="warm2" cx=".9" cy="1.1" r=".55">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".07"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
    )
    return (
        f'<rect width="{W}" height="{n(H)}" fill="url(#warm)"/>'
        f'<rect width="{W}" height="{n(H)}" fill="url(#warm2)"/>'
        f'<rect width="{W}" height="{n(H)}" fill="url(#field)" mask="url(#fieldmask)"/>'
    )


def _month_total(s: dict, mo: dict) -> int:
    return sum(max(0, d["count"]) for wk in s["weeks"] for d in wk
               if (d["date"].year, d["date"].month) == (mo["y"], mo["m"]))


def _header(doc: Doc, s: dict, months: list[dict]) -> str:
    y = Y_HEAD
    out = [brand.mark(L - 2, y - 17, 22)]
    title = "Contribution activity"
    out.append(doc.text(L + 28, y, title, face="sans-500", size=15.5, fill=TEXT_1, ls=-0.2))
    ex = L + 28 + width(title, "sans-500", 15.5, -0.2) + 12
    eyebrow = "Last 3 months"
    out.append(_mono(doc, ex, y, eyebrow, em=0.14))
    left_end = ex + width(eyebrow.upper(), MONO, LBL, track(LBL, 0.14))

    # window totals, right aligned: numbers bright, words quiet; zeros left out
    live = [m for m in months if not m["missing"]]
    if not live:
        # no activity log in this snapshot: the calendar still gives the window's total
        v = sum(_month_total(s, m) for m in months)
        out.append(doc.runs(R, y, [
            {"text": f"{v:,} ", "face": MONO_B, "size": LBL, "fill": TEXT_1 if v else TEXT_3, "ls": track(LBL, .12)},
            {"text": "CONTRIBUTION" if v == 1 else "CONTRIBUTIONS", "face": MONO, "size": LBL, "fill": TEXT_3,
             "ls": track(LBL, .12)},
        ], anchor="end"))
        return "".join(out)
    tot = [
        (sum(m["commits"] for m in live), "commit", "commits"),
        (sum(m["pull_requests"] for m in live), "pull request", "pull requests"),
        (sum(m["issues"] for m in live), "issue", "issues"),
        (sum(len(m["created"]) for m in live), "new repo", "new repos"),
    ]
    items = [(f"{v:,}", (one if v == 1 else many).upper()) for v, one, many in tot if v]
    if not items:
        out.append(_mono(doc, R, y, "No public activity", anchor="end", fill=CAPTION, em=0.1))
        return "".join(out)
    room = R - left_end - 28
    for em in (0.12, 0.08, 0.04, 0.0):
        ls = track(LBL, em)
        parts = []
        for i, (num, word) in enumerate(items):
            if i:
                parts.append({"text": "  ·  ", "face": MONO, "size": LBL, "fill": TEXT_4, "ls": ls})
            parts.append({"text": num + " ", "face": MONO_B, "size": LBL, "fill": TEXT_1, "ls": ls})
            parts.append({"text": word, "face": MONO, "size": LBL, "fill": TEXT_3, "ls": ls})
        tw = sum(width(p["text"], p["face"], LBL, ls) for p in parts)
        if tw <= room:
            break
        if em == 0.0 and len(items) > 1:  # still too wide: keep the largest totals
            items = items[:-1]
    out.append(doc.runs(R, y, parts, anchor="end"))
    return "".join(out)


def _day_counts(s: dict) -> dict[date, int]:
    return {d["date"]: d["count"] for wk in s["weeks"] for d in wk}


def _rail(doc: Doc, s: dict, months: list[dict], xs: list[float]) -> str:
    """The month rail across the top, with a node + label per month."""
    out = []
    _, _, cap = fonts.metrics(MONO_B, 11)
    ty = Y_RAIL + cap / 2
    upd = s["updated"]
    segs = []
    for i, (mo, x) in enumerate(zip(months, xs)):
        cx = x + NODE
        name = calendar.month_name[mo["m"]].upper()
        ls = track(11, 0.14)
        lx = x + IND  # one left edge per column: label, strip, total and entries
        out.append(doc.runs(lx, ty, [
            {"text": name, "face": MONO_B, "size": 11, "fill": TEXT_1 if i == 0 else HEADING, "ls": ls},
            {"text": f" {mo['y']}", "face": MONO, "size": 11, "fill": TEXT_3, "ls": ls},
        ], cls="fade", attrs=f'style="--t:{T_INTRO + .15 + i * .18:.2f}s"'))
        end = lx + width(name, MONO_B, 11, ls) + width(f" {mo['y']}", MONO, 11, ls)
        seg_end = xs[i + 1] + NODE - 9 if i + 1 < len(xs) else R
        if mo["y"] == upd.year and mo["m"] == upd.month and not mo["missing"]:
            # the month in progress: an ember tag ending its stretch of rail
            label = f"To {upd.strftime('%b').upper()} {upd.day}"
            cw_ = width(label.upper(), MONO, LBL, track(LBL, 0.12)) + 16
            tx = x + COLW - cw_
            if tx > end + 24:
                out.append(
                    f'<g class="fade" style="--t:{T_INTRO + .5:.2f}s">'
                    f'<rect x="{n(tx + .5)}" y="{n(Y_RAIL - 10.5)}" width="{n(cw_ - 1)}" height="21" rx="4" '
                    f'fill="{EMBER}" fill-opacity=".08" stroke="{EMBER}" stroke-opacity=".55"/>'
                    + _mono(doc, tx + 8, Y_RAIL + 3.6, label, fill=EMBER, em=0.12)
                    + "</g>"
                )
                segs.append((end + 12, tx - 8))
                segs.append((tx + cw_ + 8, seg_end))
                continue
        segs.append((end + 12, seg_end))
    # each stretch of rail draws itself left to right, in reading order (one
    # multi-segment path scaled as a whole would squeeze its pieces together)
    rail = [
        f'<path class="draw-x" style="--t:{T_INTRO + .12 * k:.2f}s" d="M{n(a)} {Y_RAIL}H{n(b)}" stroke="{LINE_1}"/>'
        for k, (a, b) in enumerate((a, b) for a, b in segs if b - a >= 10)  # no stubs
    ]
    out.insert(0, "".join(rail))

    # nodes: the newest month burns ember and breathes; older months are rings
    for i, (mo, x) in enumerate(zip(months, xs)):
        cx = x + NODE
        t = T_INTRO + .1 + i * .18
        if i == 0 and not mo["missing"]:
            out.append(
                f'<circle class="ripple" cx="{n(cx)}" cy="{Y_RAIL}" r="7" stroke="{EMBER_HI}" stroke-width="1" opacity="0"/>'
                f'<g class="pop" style="--t:{t:.2f}s"><circle cx="{n(cx)}" cy="{Y_RAIL}" r="7.5" fill="{EMBER}" fill-opacity=".14"/>'
                f'<circle cx="{n(cx)}" cy="{Y_RAIL}" r="4.2" fill="{EMBER}"/></g>'
            )
        else:
            out.append(
                f'<circle class="pop" style="--t:{t:.2f}s" cx="{n(cx)}" cy="{Y_RAIL}" r="4.2" fill="{BG_0}" '
                f'stroke="{LINE_2}" stroke-width="1.3"/>'
            )

    # day strips: each month's contribution calendar, one bar per day
    counts = _day_counts(s)
    levels = {d["date"]: d["level"] for wk in s["weeks"] for d in wk}
    peak = 0
    for mo in months:
        for d in range(1, calendar.monthrange(mo["y"], mo["m"])[1] + 1):
            peak = max(peak, counts.get(date(mo["y"], mo["m"], d), 0))
    for i, (mo, x) in enumerate(zip(months, xs)):
        nd = calendar.monthrange(mo["y"], mo["m"])[1]
        x0 = x + IND
        pitch = CW / nd
        bw = min(3.6, pitch * .52)
        bars, total = [], 0
        for d in range(1, nd + 1):
            day = date(mo["y"], mo["m"], d)
            bx = x0 + (d - 1) * pitch + (pitch - bw) / 2
            if day > s["today"] or day not in counts:  # not lived yet: a fainter dot
                bars.append(f'<circle cx="{n(bx + bw / 2)}" cy="{n(Y_STRIP - 1.1)}" r=".75" fill="{DOT}" opacity=".6"/>')
                continue
            c = counts[day]
            total += max(0, c)
            if c <= 0:
                bars.append(f'<circle cx="{n(bx + bw / 2)}" cy="{n(Y_STRIP - 1.1)}" r="1.1" fill="{DOT}"/>')
                continue
            h = 3 + (STRIP_H - 3) * (c / peak) ** .5
            col = LEVELS[max(1, levels.get(day, 1))]
            bars.append(f'<rect x="{n(bx)}" y="{n(Y_STRIP - h)}" width="{n(bw)}" height="{n(h)}" rx="{n(min(1.2, bw / 2))}" fill="{col}"/>')
        out.append(f'<g class="rise" style="--t:{T_INTRO + .35 + i * .18:.2f}s">{"".join(bars)}</g>')
        # the month's total, straight off the strip above it (the same calendar)
        # (a zero is a value like any other, just quieter)
        label = [{"text": f"{total:,} ", "face": MONO_B, "size": LBL, "fill": TEXT_1 if total else TEXT_3,
                  "ls": track(LBL, .12)},
                 {"text": "CONTRIBUTION" if total == 1 else "CONTRIBUTIONS", "face": MONO, "size": LBL,
                  "fill": TEXT_3 if total else CAPTION, "ls": track(LBL, .12)}]
        out.append(doc.runs(x0, Y_SUM, label, cls="fade", attrs=f'style="--t:{T_INTRO + .55 + i * .18:.2f}s"'))
        # today, in the month in progress: a short ember cursor under its day that
        # breathes (a caret under a tall bar read as "!")
        t = s["today"]
        if (t.year, t.month) == (mo["y"], mo["m"]) and t in counts:
            tx = x0 + (t.day - 0.5) * pitch
            cw_ = max(7.0, pitch + 1.6)  # wider than a bar: a ground mark, not a dot
            out.append(
                f'<g class="fade" style="--t:{T_INTRO + .9 + i * .18:.2f}s">'
                f'<rect class="today" x="{n(tx - cw_ / 2)}" y="{n(Y_STRIP + 2.6)}" width="{n(cw_)}" height="1.6" '
                f'rx=".8" fill="{EMBER}"/></g>'
            )
    return "".join(out)


def _repo_name(doc: Doc, x: float, y: float, full: str, max_w: float, login: str, *, size: float = 14) -> str:
    """owner/name with a quiet owner and a bright name, measured to fit `max_w`.
    Too long: the viewer's own login goes first (it's their profile), then a
    long foreign owner is shortened, and only then the name itself."""
    owner, name = _split(full)
    q, b = "sans-400", "sans-500"

    def w(o: str, nm: str) -> float:
        return (width(o + "/", q, size) if o else 0) + width(nm, b, size)

    if owner and w(owner, name) > max_w:
        if owner.lower() == login.lower():
            owner = ""
        else:
            keep = max_w - width("/", q, size) - width(name, b, size)
            owner = _ellipsize(owner, q, size, max(keep, width("abc…", q, size)))
    if w(owner, name) > max_w:
        name = _ellipsize(name, b, size, max_w - (width(owner + "/", q, size) if owner else 0))
    parts = []
    if owner:
        parts += [{"text": owner, "face": q, "size": size, "fill": CAPTION},
                  {"text": "/", "face": q, "size": size, "fill": TEXT_4}]
    parts.append({"text": name, "face": b, "size": size, "fill": TEXT_1})
    return doc.runs(x, y, parts)


def _entry(doc: Doc, b: dict, x: float, y: float, gmax: int, t: float, login: str) -> tuple[str, str]:
    """One entry at title baseline y. Returns (svg, its bars: they animate on their own clock)."""
    quiet = b["kind"] == "private"
    out = []
    tf = TEXT_3 if quiet else TEXT_1
    parts = [{"text": txt, "face": face, "size": T_SIZE, "fill": tf} for txt, face in b["title"]]
    tw = sum(width(p["text"], p["face"], T_SIZE) for p in parts)
    if tw > CW:  # never in practice (titles are short); shrink rather than overflow
        k = CW / tw
        for p in parts:
            p["size"] = T_SIZE * k
    out.append(doc.runs(x, y, parts))
    yy = y
    if b.get("caption"):
        yy += CAP_GAP
        out.append(_mono(doc, x, yy, b["caption"], fill=CAPTION if quiet else TEXT_3, em=0.12, max_w=CW))
    bars = []
    if b.get("rows"):
        k = b["show"]
        rows = b["rows"][:k]
        yy += ROW1
        for j, r in enumerate(rows):
            if b["kind"] == "commits":
                cnt = f"{r['commits']:,}"
                cw_ = width(cnt, MONO, 11.5, track(11.5, .04))
                out.append(doc.text(x + CW, yy, cnt, face=MONO, size=11.5, fill=TEXT_2, ls=track(11.5, .04), anchor="end"))
                out.append(_repo_name(doc, x, yy, r["name"], CW - cw_ - 14, login))
                by = yy + 8
                bw_ = max(4.0, CW * r["commits"] / gmax)
                out.append(f'<rect x="{n(x)}" y="{n(by)}" width="{n(CW)}" height="4" rx="2" fill="{LINE_1}" opacity=".75"/>')
                bars.append(
                    f'<rect class="grow" style="--t:{t + .25 + j * .07:.2f}s" x="{n(x)}" y="{n(by)}" '
                    f'width="{n(bw_)}" height="4" rx="2" fill="url(#bar)"/>'
                )
                yy += C_ROW
            else:
                out.append(_repo_name(doc, x, yy, r["name"], CW, login))
                bits = ([r["language"]] if r["language"] else []) + [r["date"].strftime("%b ") + str(r["date"].day)]
                out.append(_mono(doc, x, yy + 16, " · ".join(bits), fill=CAPTION, em=0.1, max_w=CW))
                yy += K_ROW
        yy -= _row_pitch(b)
        yy += 12 if b["kind"] == "commits" else 16
        if k < len(b["rows"]):
            rest = b["rows"][k:]
            if b["kind"] == "commits":
                more = f"+{len(rest)} more · {_plural(sum(r['commits'] for r in rest), 'commit', 'commits')}"
            else:
                more = f"+{len(rest)} more"
            yy += MORE_H
            out.append(_mono(doc, x, yy - 4, more, fill=CAPTION, em=0.12, max_w=CW))
    return "".join(out), "".join(bars)


def _column(doc: Doc, mo: dict, blocks: list[dict], x: float, gmax: int, t0: float, login: str) -> tuple[str, float, float]:
    """A month's entries down its sub-rail. Returns (svg, rail end y, bottom y)."""
    cx = x + NODE
    ex = x + IND
    out, bars = [], []
    _, _, tcap = fonts.metrics("sans-500", T_SIZE)
    y = Y_E0
    if not blocks:
        msg = "Not in this snapshot" if mo["missing"] else "No public activity"
        cy = y - tcap / 2
        # a calm dashed rail through an empty ring, trailing off below it
        gid = doc.uid("tail")
        doc.defs(
            f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{n(cy + 8)}" x2="0" y2="{n(cy + 58)}">'
            f'<stop offset="0" stop-color="{LINE_2}" stop-opacity=".55"/>'
            f'<stop offset="1" stop-color="{LINE_2}" stop-opacity="0"/></linearGradient>'
        )
        out.append(
            f'<path class="fade" style="--t:{t0:.2f}s" d="M{n(cx)} {Y_RAIL + 7}V{n(cy - 8)}" stroke="{LINE_1}" '
            f'stroke-dasharray="2 4" stroke-linecap="round"/>'
            f'<path class="fade" style="--t:{t0 + .3:.2f}s" d="M{n(cx)} {n(cy + 8)}V{n(cy + 58)}" '
            f'stroke="url(#{gid})" stroke-dasharray="2 4" stroke-linecap="round"/>'
            f'<g class="fade" style="--t:{t0 + .15:.2f}s">'
            f'<circle cx="{n(cx)}" cy="{n(cy)}" r="4" fill="{BG_0}" stroke="{LINE_2}" stroke-opacity=".7" stroke-dasharray="1.6 2"/>'
            + doc.text(ex, y, msg, face="sans-400", size=T_SIZE, fill=TEXT_3)
            + "</g>"
        )
        return "".join(out), cy, y + DESC
    badges = []
    last = y
    for i, b in enumerate(blocks):
        t = t0 + i * .2
        cy = y - tcap / 2
        last = cy
        quiet = b["kind"] == "private"
        tint = TINT[b["kind"]]
        badges.append(
            f'<g class="pop" style="--t:{t:.2f}s">'
            f'<circle cx="{n(cx)}" cy="{n(cy)}" r="10.5" fill="{BG_1}" stroke="{tint}" stroke-opacity="{".3" if quiet else ".5"}"/>'
            + _icon(b["kind"], cx, cy, tint)
            + "</g>"
        )
        svg, bar = _entry(doc, b, ex, y, gmax, t, login)
        out.append(f'<g class="fade" style="--t:{t + .08:.2f}s">{svg}</g>')
        bars.append(bar)
        y += _height(b) + E_GAP
    bottom = y - E_GAP
    rail_len = last - 10.5 - (Y_RAIL + 7)
    rail = (
        f'<path class="draw-y" style="--t:{t0 - .15:.2f}s;--len:{n(rail_len)}" d="M{n(cx)} {Y_RAIL + 7}V{n(last - 10.5)}" '
        f'stroke="{LINE_1}" stroke-dasharray="{n(rail_len)}"/>'
    )
    return rail + "".join(badges) + "".join(out) + "".join(bars), last, bottom


def _signals(doc: Doc, cols: list[tuple[float, float, bool]]) -> str:
    """Ambient: an ember signal runs down each populated sub-rail now and then
    (hidden in the static frame)."""
    out = []
    k = 0
    for cx, end, live in cols:
        if not live or end - Y_RAIL < 40:
            continue
        d = end - (Y_RAIL + 6)
        out.append(
            f'<g class="sig" style="--o:{4.2 + k * 2.6:.1f}s;--len:{n(d)}px">'
            f'<circle cx="{n(cx)}" cy="{Y_RAIL + 6}" r="6" fill="url(#spark)" opacity=".8"/>'
            f'<circle cx="{n(cx)}" cy="{Y_RAIL + 6}" r="1.6" fill="{EMBER_HI}"/></g>'
        )
        k += 1
    return "".join(out)


def _footer(doc: Doc, s: dict, y_rule: float) -> str:
    y = y_rule + 22
    _, _, cap = fonts.metrics(MONO, LBL)
    out = [f'<path d="M{n(L)} {n(y_rule)}H{n(R)}" stroke="{LINE_1}"/>']
    out.append(
        f'<circle cx="{n(L + 3)}" cy="{n(y - cap / 2)}" r="3" fill="{OK}">'
        '<animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
    )
    out.append(
        doc.runs(L + 14, y, [
            {"text": "UPDATED ", "face": MONO_B, "size": LBL, "fill": TEXT_1, "ls": track(LBL, 0.14)},
            {"text": f"{s['updated'].isoformat()} UTC · PUBLIC REPOSITORIES", "face": MONO, "size": LBL,
             "fill": TEXT_3, "ls": track(LBL, 0.1)},
        ])
    )
    out.append(_mono(doc, R, y, "Refreshed daily by GitHub Actions", anchor="end", em=0.1, fill=TEXT_3))
    return "".join(out)


def _desc(s: dict, months: list[dict]) -> str:
    parts = []
    for mo in months:
        label = (f"{calendar.month_name[mo['m']]} {mo['y']} "
                 f"({_plural(_month_total(s, mo), 'contribution', 'contributions')} on the calendar)")
        if mo["missing"]:
            parts.append(f"{label}: activity log not in this snapshot.")
            continue
        bits = []
        if mo["repos"]:
            names = ", ".join(f"{r['name']} {r['commits']}" for r in mo["repos"])
            bits.append(f"created {_plural(mo['commits'], 'commit', 'commits')} in "
                        f"{_plural(len(mo['repos']), 'repository', 'repositories')} ({names})")
        if mo["pull_requests"]:
            bits.append("opened " + _plural(mo["pull_requests"], "pull request", "pull requests"))
        if mo["issues"]:
            bits.append("opened " + _plural(mo["issues"], "issue", "issues"))
        if mo["created"]:
            names = ", ".join(r["name"] + (f" ({r['language']})" if r["language"] else "") for r in mo["created"])
            bits.append(f"created {_plural(len(mo['created']), 'repository', 'repositories')}: {names}")
        if mo["private"]:
            bits.append(_plural(mo["private"], "contribution", "contributions") + " in private repositories")
        parts.append(f"{label}: " + ("; ".join(bits) if bits else "no public activity") + ".")
    return (" ".join(parts) + f" Updated {s['updated'].isoformat()} UTC from the GitHub GraphQL API.")


# ---------------------------------------------------------------------------
def render(s: dict) -> dict[str, str]:
    months = _months(s)
    xs = [L + i * (COLW + GAP) for i in range(3)]
    cols = [_blocks(mo) for mo in months]
    budget = H_MAX - Y_E0 - FOOT
    _fit(cols, budget)
    col_h = max(_col_height(b) for b in cols)
    H = max(H_MIN, min(H_MAX, Y_E0 + col_h + FOOT))
    y_rule = H - FOOT + 30

    gmax = max([r["commits"] for mo in months for r in mo["repos"]] + [1])
    doc = Doc(W, H, f"Contribution activity for @{s['login']}, last 3 months", _desc(s, months))
    doc.defs(
        f'<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{EMBER_DEEP}" stop-opacity=".75"/>'
        f'<stop offset="1" stop-color="{EMBER}"/></linearGradient>'
    )
    doc.css(
        f"@keyframes fade{{from{{opacity:0;transform:translateY(7px)}}}}",
        f".fade{{animation:fade .8s {EASE_OUT} var(--t) both}}",
        "@keyframes pop{from{opacity:0;transform:scale(.4)}}",
        f".pop{{transform-box:fill-box;transform-origin:center;animation:pop .6s {EASE_OUT} var(--t) both}}",
        "@keyframes grow{from{transform:scaleX(0)}}",
        f".grow{{transform-box:fill-box;transform-origin:left center;animation:grow 1.1s {EASE_OUT} var(--t) both}}",
        "@keyframes rise{from{transform:scaleY(0)}}",
        f".rise>*{{transform-box:fill-box;transform-origin:center bottom;animation:rise .9s {EASE_OUT} var(--t) both}}",
        "@keyframes drawx{from{transform:scaleX(0)}}",
        f".draw-x{{transform-box:fill-box;transform-origin:left center;animation:drawx 1s {EASE_OUT} var(--t) both}}",
        "@keyframes drawy{from{stroke-dashoffset:var(--len)}}",
        f".draw-y{{animation:drawy 1.2s {EASE_OUT} var(--t) both}}",
        "@keyframes ripple{0%{opacity:.8;transform:scale(1)}70%,100%{opacity:0;transform:scale(2.4)}}",
        ".ripple{transform-box:fill-box;transform-origin:center;animation:ripple 3.2s ease-out 2.2s infinite}",
        "@keyframes sig{0%{opacity:0;transform:translateY(0)}6%{opacity:1}54%{opacity:1;transform:translateY(var(--len))}"
        "60%,100%{opacity:0;transform:translateY(var(--len))}}",
        ".sig{opacity:0;animation:sig 8s ease-in-out var(--o) infinite}",
        "@keyframes beat{0%,100%{opacity:1}50%{opacity:.35}}",
        ".today{animation:beat 3.2s ease-in-out 2.2s infinite}",
    )

    body, sigs = [], []
    for i, (mo, blocks, x) in enumerate(zip(months, cols, xs)):
        svg, end, _ = _column(doc, mo, blocks, x, gmax, 0.75 + i * .22, s["login"])
        body.append(svg)
        sigs.append((x + NODE, end - 12, bool(blocks)))

    ph = H - 2 * GUTTER
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{n(ph)}" rx="20"/></clipPath>')
    doc.add(
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{n(ph)}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">',
        _backdrop(doc, H, xs),
        "</g>",
        _header(doc, s, months),
        _rail(doc, s, months, xs),
        "".join(body),
        _signals(doc, sigs),
        _footer(doc, s, y_rule),
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{n(ph - 1)}" rx="19.5" stroke="{LINE_1}"/>',
    )
    return {"activity.svg": doc.render()}
