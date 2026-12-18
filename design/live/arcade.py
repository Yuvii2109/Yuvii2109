"""Contribution arcade ("ORBITAL RADAR"): the last year as an ember radar console.

The year wraps into a dial: one spoke per week, clockwise from a seam at 12
o'clock, and the seven weekdays as rings (Sunday innermost). Every day is a
tile in the pulse card's ember ramp, so the board still reads as the
contribution calendar. One 18 s loop of CSS keyframes:

   0.0  the finished frame (= the CSS-off, reduced-motion and first-frame
        picture): the year lit, the rim cleared, the boss locked and every
        counter on its final value
   1.8  rewind: the HUD blinks to zero, the arm whips back counter-clockwise
        and the board drops to ghosts behind it
   2.4  arming: a calibration ring runs out from the hub
   3.0  sweep: the cyan arm acquires each week; active days ping ember to
        green, the green "cleared" rim follows the arm, the odometers roll up
        from the real running totals and COMBO xN pops when a real run of 3+
        days ends
     ~  boss (the best day): the arm slows, lock lines converge and the
        reticle closes; on lock a beam runs up the spoke, the tile flashes
        white-hot, shock rings, +N, HI-SCORE pays out, the reticle locks green
  13.0  back at the seam: a green clear wave, YEAR CLEARED, the hub flips to
        the end card and the flares run a victory lap; the hub flips back and
        the loop lands on the finished frame.

Every number on screen comes from `s` (pulse.stats). No private repository
names are used anywhere; the output is deterministic for the same `s`.
"""

from __future__ import annotations

import bisect
import math

import brand
import fonts
from kit import (
    BG_0, EMBER, EMBER_HI, FULL_W, GUTTER, LINE_1, LINE_2, OK, SIGNAL, TEXT_1, TEXT_2, TEXT_3,
    TEXT_4, Doc, esc, n, seeded, track, width,
)

W, H = FULL_W, 472
FX = FY = GUTTER
FW, FH = W - 2 * GUTTER, H - 2 * GUTTER
RADIUS = 20
CX, CY = 450.0, 236.0

# pulse.py's ramp with levels 1-2 a touch deeper, so a busy year keeps its ring structure
LEVELS = ["#17191e", "#40240f", "#7b4219", "#c9752e", "#fda856"]
CAPTION = "#7d8089"
WHITE_HOT = "#fff6ea"
SIGNAL_HI = "#c9f6fb"
MONO, MONO_B, NUMF = "mono-400", "mono-700", "display-650"
LBL = 10.5
CAP = fonts.metrics(MONO, LBL)[2]
DIGITS = "0123456789"

# --- dial geometry -----------------------------------------------------------
R_HOLE = 74.0  # hub radius (the score lives in here)
RING = 14.4  # radial pitch of the weekday rings
CELL_W = 11.6  # radial thickness of a day tile
GAP = 2.8  # gap between neighbouring tiles along a ring
R_OUT = R_HOLE + 7 * RING
R_RIM = 182.0  # the "cleared" rim
R_LBL = 195.0  # month labels (centre of the band)
R_TAG = 209.0  # bezel ring; the boss tag rides it, clear of the month labels
SEAM = 3  # spoke widths left open at the top, where the year starts and ends

# --- timeline (seconds) --------------------------------------------------------
T = 18.0
DUR = f"{T:g}s"
R0 = 1.8  # the finished frame holds until here, then the rewind starts
WHIP = 0.6  # the arm whips back counter-clockwise this long
SNAP = R0 + 0.17  # counters snap to zero (while blinked out)
T_BOOT = 2.35  # calibration ring
T_S = 3.0  # the arm leaves the seam
T_E = 13.0  # ... and is back at the seam
HOLD = 1.5  # it halts this long on the boss
LOCK = 0.5  # the reticle lands this long after the arm arrives
SLOW, KMIN = 30.0, 0.2  # slow-motion approach: the last SLOW degrees, down to KMIN x speed
ACC, KACC = 16.0, 0.3  # ... and the pull away after the payout
CARD_IN, CARD_OUT = 13.25, 16.5  # hub end card
LAP0, LAP = 13.45, 1.1  # victory lap: the flares chase once round the dial
FPS = 15  # odometer tally rate
ROLL = 0.12  # one digit roll
GHOST = 0.16  # opacity of an unscanned day

# --- side columns ----------------------------------------------------------------
LX0, LX1 = 32.0, 226.0
RX0, RX1 = 674.0, 868.0
ROWS = (128.0, 224.0, 320.0)  # HUD number baselines
RULES = (86.0, 182.0, 278.0, 374.0)
NUM = 34  # HUD numeral size


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def f1(v: float) -> str:
    s = f"{v:.1f}"
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


def pc(t: float) -> str:
    """Seconds into the loop -> keyframe percentage."""
    p = max(0.0, min(100.0, t / T * 100))
    s = f"{p:.3f}".rstrip("0").rstrip(".")
    return s or "0"


def pt(r: float, a: float) -> tuple[float, float]:
    """Polar -> SVG, `a` in degrees clockwise from 12 o'clock."""
    rad = math.radians(a)
    return CX + r * math.sin(rad), CY - r * math.cos(rad)


def arc(r: float, a0: float, a1: float) -> str:
    x0, y0 = pt(r, a0)
    x1, y1 = pt(r, a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return f"M{f1(x0)} {f1(y0)}A{f1(r)} {f1(r)} 0 {large} 1 {f1(x1)} {f1(y1)}"


def arc_ccw(r: float, a0: float, a1: float) -> str:
    """Counter-clockwise from a0 down to a1 (keeps bottom-half text upright)."""
    x0, y0 = pt(r, a0)
    x1, y1 = pt(r, a1)
    large = 1 if (a0 - a1) % 360 > 180 else 0
    return f"M{f1(x0)} {f1(y0)}A{f1(r)} {f1(r)} 0 {large} 0 {f1(x1)} {f1(y1)}"


def circle_d(r: float) -> str:
    """Full circle from 12 o'clock, clockwise (dash patterns start at the seam)."""
    return (
        f"M{f1(CX)} {f1(CY - r)}A{f1(r)} {f1(r)} 0 1 1 {f1(CX)} {f1(CY + r)}"
        f"A{f1(r)} {f1(r)} 0 1 1 {f1(CX)} {f1(CY - r)}"
    )


def keyframes(name: str, frames: list[tuple[float, str]]) -> str:
    """frames: [(seconds, css)] -> @keyframes; equal percentages merge (last wins)."""
    seen: dict[str, str] = {}
    for t, css in frames:
        seen[pc(t)] = css
    return f"@keyframes {name}{{{''.join(f'{p}%{{{css}}}' for p, css in seen.items())}}}"


class Anim:
    """Registers one keyframes rule + its class; returns the class name."""

    def __init__(self, doc: Doc):
        self.doc = doc
        self.k = 0

    def __call__(self, frames, timing: str = "linear", *, name: str | None = None, origin: str | None = None,
                 extra: str = "") -> str:
        if name is None:
            self.k += 1
            name = f"a{self.k}"
        box = f"transform-box:fill-box;transform-origin:{origin};" if origin else ""
        self.doc.css(keyframes(name, frames), f".{name}{{{box}{extra}animation:{name} {DUR} {timing} infinite}}")
        return name


def mono(doc: Doc, x, y, text, *, fill=TEXT_3, size=LBL, em=0.14, anchor="start", face=MONO, attrs="") -> str:
    return doc.text(x, y, text.upper(), face=face, size=size, fill=fill, ls=track(size, em), anchor=anchor, attrs=attrs)


def fit_em(text: str, face: str, size: float, em: float, max_w: float) -> float:
    for e in (em, em * 0.75, em * 0.5, 0.04, 0.0):
        if width(text, face, size, track(size, e)) <= max_w:
            return e
    return 0.0


def mon(d) -> str:
    return d.strftime("%b").upper()


def md(d) -> str:
    return f"{mon(d)} {d.day}"


def mdy(d) -> str:
    return f"{mon(d)} {d.day} {d.year}"


def ease_io(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def whip_angle(t: float) -> float:
    """The rewind: the arm goes from 360 back to 0 (counter-clockwise), eased."""
    return 360.0 * (1 - ease_io((t - R0) / WHIP))


def whip_time(a: float) -> float:
    """When the rewinding arm passes angle `a`."""
    target = 1 - a / 360.0
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if ease_io(mid) < target:
            lo = mid
        else:
            hi = mid
    return R0 + WHIP * (lo + hi) / 2


# ---------------------------------------------------------------------------
# geometry + clock
# ---------------------------------------------------------------------------
class Dial:
    def __init__(self, weeks: list[list[dict]]):
        self.weeks = weeks
        self.ncol = len(weeks)
        self.U = 360 / (self.ncol + SEAM)

    def phi(self, c: float) -> float:  # spoke centre angle
        return (SEAM / 2 + c + 0.5) * self.U

    def edge(self, c: float) -> float:  # leading edge of spoke c
        return (SEAM / 2 + c) * self.U

    @staticmethod
    def rmid(w: int) -> float:
        return R_HOLE + (w + 0.5) * RING

    def half(self, w: int) -> float:
        return self.U / 2 - math.degrees(GAP / 2 / self.rmid(w))

    def cell(self, c: int, w: int) -> str:
        a, h = self.phi(c), self.half(w)
        return arc(self.rmid(w), a - h, a + h)

    def centre(self, c: int, w: int) -> tuple[float, float]:
        return pt(self.rmid(w), self.phi(c))


class Clock:
    """The arm's schedule. Constant speed, except a slow-motion approach to the
    boss (easing down to KMIN), a halt of HOLD seconds on it, and a pull away."""

    def __init__(self, bphi: float | None):
        self.bphi = bphi
        self.hold = HOLD if bphi is not None else 0.0
        grid = [i * 0.25 for i in range(1441)]
        if bphi is not None:
            grid = sorted(set(grid) | {bphi, max(0.0, bphi - SLOW), min(360.0, bphi + ACC)})

        def speed(a: float) -> float:
            if bphi is None:
                return 1.0
            if bphi - SLOW <= a < bphi:
                x = (bphi - a) / SLOW
                return KMIN + (1 - KMIN) * x * x
            if bphi <= a < bphi + ACC:
                x = (a - bphi) / ACC
                return KACC + (1 - KACC) * (1 - (1 - x) ** 2)
            return 1.0

        cum = [0.0]
        for a0, a1 in zip(grid, grid[1:]):
            cum.append(cum[-1] + (a1 - a0) / speed((a0 + a1) / 2))
        k = (T_E - T_S - self.hold) / cum[-1]
        self.A = grid
        self.B = [T_S + c * k for c in cum]  # time without the hold
        self.tb = self._base(bphi) if bphi is not None else None
        self.t_slow = self._base(max(0.0, bphi - SLOW)) if bphi is not None else None
        self.t_acc = self._base(min(360.0, bphi + ACC)) + self.hold if bphi is not None else None

    def _base(self, a: float) -> float:
        i = bisect.bisect_left(self.A, a)
        if i <= 0:
            return self.B[0]
        if i >= len(self.A):
            return self.B[-1]
        a0, a1 = self.A[i - 1], self.A[i]
        return self.B[i - 1] + (self.B[i] - self.B[i - 1]) * (a - a0) / (a1 - a0)

    def at(self, a: float) -> float:
        t = self._base(a)
        if self.bphi is not None and a > self.bphi + 1e-6:
            t += self.hold
        return t

    def angle(self, t: float) -> float:
        if t <= T_S:
            return 0.0
        if t >= T_E:
            return 360.0
        if self.tb is not None:
            if self.tb <= t <= self.tb + self.hold:
                return self.bphi
            if t > self.tb + self.hold:
                t -= self.hold
        i = bisect.bisect_left(self.B, t)
        i = max(1, min(len(self.B) - 1, i))
        t0, t1 = self.B[i - 1], self.B[i]
        return self.A[i - 1] + (self.A[i] - self.A[i - 1]) * ((t - t0) / (t1 - t0) if t1 > t0 else 0)

    def samples(self) -> list[float]:
        """Keyframe times for the arm (linear between them)."""
        ts = [T_S, T_E]
        if self.tb is not None:
            ts += [self.tb, self.tb + self.hold]
            for a0, a1 in ((self.t_slow, self.tb), (self.tb + self.hold, self.t_acc)):
                k = max(1, int((a1 - a0) / 0.07))
                ts += [a0 + (a1 - a0) * i / k for i in range(k + 1)]
        return sorted(set(round(t, 4) for t in ts))


# ---------------------------------------------------------------------------
# odometers: per-digit strips, rolled by keyframes built from the real counts
# ---------------------------------------------------------------------------
def tally(events: list[tuple[float, int]], final: int) -> list[tuple[float, int]]:
    """[(t, value)] for a counter: the final value at 0, a snap to 0 during the
    rewind blink, then an arcade tally chasing each target as the arm acquires
    it (decreases, i.e. a broken streak, drop at once). Ends on `final`."""
    if final == 0 and not any(v for _, v in events):
        return [(0.0, 0)]
    out = [(0.0, final), (SNAP, 0)]
    cur = target = i = k = 0
    while True:
        t = round(T_S + k / FPS, 4)
        if t > T_E + 1.0:
            break
        while i < len(events) and events[i][0] <= t + 1e-9:
            target = events[i][1]
            i += 1
        if t >= T_E + 0.2:
            target = final
        if cur != target:
            d = target - cur
            cur = target if d < 0 else cur + max(1, math.ceil(d * 0.45))
            out.append((t, cur))
        k += 1
    if cur != final:
        out.append((T_E + 1.05, final))
    return out


def _strip_frames(states: list[tuple[float, object]]) -> tuple[list[tuple[float, int]], object]:
    """Positions of one digit strip over time. Position 0 is the final state, so the
    static (unanimated) strip reads the finished number. Digits roll forward through
    a doubled 0-9 run; leading blanks sit just above."""
    fin = states[0][1]
    lead_final = fin == "L"

    def cands(st) -> list[int]:
        if lead_final:
            return [0] if st == "L" else [1 + st, 11 + st]
        return [-1] if st == "L" else [(st - fin) % 10, (st - fin) % 10 + 10]

    wrap = 11 if lead_final else 10
    seq, cur = [], fin
    for t, st in states[1:]:
        if st != cur:
            seq.append((t, st))
            cur = st
    p = 0
    frames: list[tuple[float, int]] = [(0.0, 0)]
    for i, (t, st) in enumerate(seq):
        nxt = seq[i + 1][0] if i + 1 < len(seq) else T
        c = cands(st)
        if frames[-1][0] < t - 0.002:
            frames.append((t, p))
        if abs(t - SNAP) < 1e-6 or st == "L":
            q = c[0]
            d = 0.001 if abs(t - SNAP) < 1e-6 else min(ROLL, (nxt - t) * 0.8)
        else:
            q = min(v for v in c if v > p)
            d = min(ROLL, (nxt - t) * 0.8)
        frames.append((t + d, q))
        p = q
        if p >= wrap:
            frames.append((t + d + 0.001, p - 10))
            p -= 10
    frames.append((T, p))
    return frames, fin


def odometer(doc: Doc, anim: Anim, series, final: int, *, x: float, y: float, size: float, anchor: str,
             top: str, bot: str, lead: str | None, face: str = NUMF) -> tuple[str, float]:
    """Rolling number (left/centre/right aligned at x). Each digit is a <text> strip in a
    soft drum window. Slot widths follow the FINAL digits (halfway to the widest digit),
    so the resting number is set like type, not like a tabular counter. `lead` colours
    leading zeros (None = blank). Returns (svg, width)."""
    vmax = max([v for _, v in series] + [final, 0])
    nd = len(str(vmax))
    wmax = max(width(d, face, size) for d in DIGITS)
    cw = width(",", face, size) + size * 0.04
    slots: list[tuple[str, int]] = []
    for k in range(nd - 1, -1, -1):
        slots.append(("d", k))
        if k and k % 3 == 0:
            slots.append(("c", k))

    def state(v: int, kind: str, k: int):
        if kind == "d":
            return "L" if (k > 0 and v < 10 ** k) else (v // 10 ** k) % 10
        return "on" if v >= 10 ** k else "L"

    sws = []
    for kind, k in slots:
        if kind == "c":
            sws.append(cw)
            continue
        st = state(final, kind, k)
        wf = wmax if st == "L" else width(str(st), face, size)
        sws.append(wf + (wmax - wf) * 0.3)
    tw = sum(sws)
    x0 = x - tw if anchor == "end" else x - tw / 2 if anchor == "middle" else x
    cap = fonts.metrics(face, size)[2]
    lh = round(size * 1.3, 1)
    uid = doc.uid("od")
    fam = doc.font(face, DIGITS + ",")
    top_pad, bot_pad = size * 0.26, size * 0.24
    wy, wh = y - cap - top_pad, cap + top_pad + bot_pad
    f_in, f_out = round(top_pad * 0.8 / wh, 3), round((top_pad + cap + bot_pad * 0.25) / wh, 3)
    doc.defs(
        f'<linearGradient id="{uid}g" gradientUnits="userSpaceOnUse" spreadMethod="repeat" '
        f'x1="0" y1="{f1(y - cap)}" x2="0" y2="{f1(y - cap + lh)}">'
        f'<stop offset="0" stop-color="{top}"/><stop offset="{n(round(cap / lh, 3))}" stop-color="{bot}"/>'
        f'<stop offset="1" stop-color="{bot}"/></linearGradient>'
        f'<linearGradient id="{uid}f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset="{n(f_in)}" stop-color="#fff"/><stop offset="{n(f_out)}" stop-color="#fff"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="{uid}m" maskUnits="userSpaceOnUse" x="{f1(x0 - 6)}" y="{f1(wy)}" width="{f1(tw + 12)}" '
        f'height="{f1(wh)}"><rect x="{f1(x0 - 6)}" y="{f1(wy)}" width="{f1(tw + 12)}" height="{f1(wh)}" '
        f'fill="url(#{uid}f)"/></mask>'
    )
    animated = len(series) > 1
    blink = ' class="blk"' if animated else ""
    out = [f'<g{blink} mask="url(#{uid}m)" font-family="{esc(fam)}" font-size="{n(size)}" text-anchor="middle">']
    xx = x0
    for (kind, k), sw in zip(slots, sws):
        cx = xx + sw / 2
        xx += sw
        states = [(t, state(v, kind, k)) for t, v in series]
        fin = states[0][1]
        if kind == "c":
            if lead:
                out.append(f'<text x="{f1(cx)}" y="{f1(y)}" fill="{lead}">,</text>')
            fr, last = [], None
            for t, st in states:
                if st != last:
                    fr.append((t, "opacity:1" if st == "on" else "opacity:0"))
                    last = st
            cls = ""
            if len(fr) > 1:
                fr.append((T, fr[-1][1]))
                cls = f' class="{anim(fr, "step-end")}"'
            op = "" if fin == "on" else ' opacity="0"'
            out.append(f'<text{cls}{op} x="{f1(cx)}" y="{f1(y)}" fill="url(#{uid}g)">,</text>')
            continue
        frames, fin = _strip_frames(states)
        ps = [p for _, p in frames]
        lo, hi = min(ps), max(ps)
        spans = []
        for p in range(lo, hi + 1):
            if fin == "L":
                st = "L" if p == 0 else (p - 1) % 10
            else:
                st = "L" if p == -1 else (fin + p) % 10
            yy = f1(y + p * lh)
            if st == "L":
                if lead:
                    spans.append(f'<tspan x="{f1(cx)}" y="{yy}" fill="{lead}">0</tspan>')
            else:
                spans.append(f'<tspan x="{f1(cx)}" y="{yy}">{st}</tspan>')
        cls = ""
        if len(set(ps)) > 1:
            css = [(t, "translate:none" if p == 0 else f"translate:0 {f1(-p * lh)}px") for t, p in frames]
            cls = f' class="{anim(css, "cubic-bezier(.2,.75,.3,1)")}"'
        out.append(f'<text{cls} fill="url(#{uid}g)">{"".join(spans)}</text>')
    out.append("</g>")
    return "".join(out), tw


# ---------------------------------------------------------------------------
# the dial
# ---------------------------------------------------------------------------
class Radar:
    def __init__(self, doc: Doc, anim: Anim, s: dict):
        self.doc, self.anim, self.s = doc, anim, s
        self.dial = Dial(s["weeks"])
        weeks = s["weeks"]
        self.active = [(c, d) for c, wk in enumerate(weeks) for d in wk if d["count"] > 0]
        best = s["best_day"]
        self.boss = None
        if best["count"] > 0:
            for c, wk in enumerate(weeks):
                if any(d["date"] == best["date"] for d in wk):
                    self.boss = (c, best)
        self.clock = Clock(self.dial.phi(self.boss[0]) if self.boss else None)
        self.acq, self.rw = [], []
        for c in range(self.dial.ncol):
            t = self.clock.at(self.dial.phi(c))
            if self.boss and c == self.boss[0]:
                t += LOCK
            self.acq.append(t)
            self.rw.append(whip_time(self.dial.phi(c)))
        self.tl = self.acq[self.boss[0]] if self.boss else None
        self.top = self._top_days()
        self.col_of = {d["date"]: c for c, wk in enumerate(weeks) for d in wk}

    def _top_days(self) -> list[tuple[int, dict]]:
        ranked = sorted(self.active, key=lambda cd: (-cd[1]["count"], -cd[1]["date"].toordinal()))[:6]
        return sorted(ranked, key=lambda cd: cd[1]["date"])

    def boss_busy(self, t0: float, t1: float) -> bool:
        """Does [t0, t1] overlap the boss fight (approach to payout)?"""
        if not self.boss:
            return False
        return t1 >= self.clock.t_slow - 0.2 and t0 <= self.tl + 0.95

    # -- odometer series ------------------------------------------------------
    def series(self) -> dict[str, list[tuple[float, int]]]:
        s = self.s
        weeks = s["weeks"]
        allsum = sum(d["count"] for wk in weeks for d in wk)
        cum = best = run = longest = 0
        ev = {"score": [], "hi": [], "combo": [], "streak": []}
        for c, wk in enumerate(weeks):
            for d in wk:
                cum += d["count"]
                best = max(best, d["count"])
                if d["count"] > 0:
                    run += 1
                    longest = max(longest, run)
                else:
                    run = 0
            t = self.acq[c]
            last = c == len(weeks) - 1
            score = round(cum * s["total"] / allsum) if allsum else 0
            ev["score"].append((t, s["total"] if last else score))
            ev["hi"].append((t, s["best_day"]["count"] if last else best))
            ev["combo"].append((t, s["longest"] if last else longest))
            ev["streak"].append((t, s["current"] if last else run))
        finals = {"score": s["total"], "hi": s["best_day"]["count"], "combo": s["longest"], "streak": s["current"]}
        return {k: tally(v, finals[k]) for k, v in ev.items()}

    def combos(self) -> list[tuple[float, int, int]]:
        """(time, run length, spoke): the end of every real run of 3+ days, plus a
        milestone every 50 days inside very long runs. Never over the boss fight."""
        days = [(c, d) for c, wk in enumerate(self.s["weeks"]) for d in wk]
        runs, cur = [], []
        for c, d in days:
            if d["count"] > 0:
                cur.append(c)
            elif cur:
                runs.append(cur)
                cur = []
        if cur:
            runs.append(cur)
        cands = []
        for r in runs:
            if len(r) >= 3:
                cands.append((self.acq[r[-1]], len(r), r[-1]))
            if len(r) > 60:
                for m in range(50, len(r) - 20, 50):
                    cands.append((self.acq[r[m - 1]], m, r[m - 1]))
        cands.sort()
        out: list[tuple[float, int, int]] = []
        for cand in cands:
            if self.boss_busy(cand[0] - 0.2, cand[0] + 0.9):
                continue
            if out and cand[0] - out[-1][0] < 0.85:
                if cand[1] > out[-1][1]:
                    out[-1] = cand
                continue
            out.append(cand)
        return out

    # -- layers -----------------------------------------------------------------
    def backplate(self) -> str:
        doc = self.doc
        doc.defs(
            '<radialGradient id="disc" cx=".5" cy=".5" r=".5">'
            '<stop offset="0" stop-color="#0c0d11"/><stop offset=".72" stop-color="#0d0e12"/>'
            '<stop offset="1" stop-color="#0a0b0e"/></radialGradient>'
            '<radialGradient id="hub" cx=".5" cy=".5" r=".5">'
            f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".08"/>'
            f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        )
        out = [
            f'<circle cx="{n(CX)}" cy="{n(CY)}" r="{n(R_RIM + 3)}" fill="url(#disc)"/>',
            f'<circle cx="{n(CX)}" cy="{n(CY)}" r="{n(R_HOLE - 2)}" fill="url(#hub)"/>',
            # bezel: a quiet dotted ring outside the month band, notched at the cardinals
            f'<circle cx="{n(CX)}" cy="{n(CY)}" r="{n(R_TAG)}" stroke="{TEXT_4}" stroke-opacity=".55" '
            f'stroke-dasharray="1 5.2"/>',
            f'<circle cx="{n(CX)}" cy="{n(CY)}" r="{n(R_RIM)}" stroke="{LINE_1}"/>',
            f'<circle cx="{n(CX)}" cy="{n(CY)}" r="{n(R_HOLE - 4)}" stroke="{LINE_1}"/>',
        ]
        ticks = []
        for a in (90, 180, 270):
            x0, y0 = pt(R_TAG - 4, a)
            x1, y1 = pt(R_TAG + 4, a)
            ticks.append(f"M{f1(x0)} {f1(y0)}L{f1(x1)} {f1(y1)}")
        for a in (0, 90, 180, 270):
            x0, y0 = pt(R_HOLE - 4, a)
            x1, y1 = pt(R_HOLE - 9, a)
            ticks.append(f"M{f1(x0)} {f1(y0)}L{f1(x1)} {f1(y1)}")
        out.append(f'<path d="{"".join(ticks)}" stroke="{LINE_2}"/>')
        return "".join(out)

    def tiles(self) -> str:
        """Every day of the year as a level-0 tile: one dashed ring per weekday."""
        d = self.dial
        out = [f'<g stroke="{LEVELS[0]}" stroke-width="{n(CELL_W)}">']
        for w in range(7):
            r = d.rmid(w)
            circ = 2 * math.pi * r
            h = d.half(w)
            bounds = []
            for c, wk in enumerate(d.weeks):
                if any(day["weekday"] == w for day in wk):
                    a = d.phi(c)
                    bounds.append((math.radians(a - h) * r, math.radians(a + h) * r))
            if not bounds:
                continue
            pos = [0.0]
            for s0, s1 in bounds:
                pos += [round(s0, 2), round(s1, 2)]
            pos.append(round(circ, 2) + 0.01)
            dash = [0.0] + [pos[i + 1] - pos[i] for i in range(len(pos) - 1)]
            if len(dash) % 2:
                dash.append(0.0)
            out.append(f'<path d="{circle_d(r)}" stroke-dasharray="{" ".join(n(round(v, 2)) for v in dash)}"/>')
        out.append("</g>")
        return "".join(out)

    def rim(self) -> str:
        """Spoke ticks, month ticks; month label positions (year-tagged where a
        month name appears twice, i.e. on both sides of the seam)."""
        d = self.dial
        ticks = []
        for c in range(d.ncol):
            x0, y0 = pt(R_RIM - 3, d.phi(c))
            x1, y1 = pt(R_RIM, d.phi(c))
            ticks.append(f"M{f1(x0)} {f1(y0)}L{f1(x1)} {f1(y1)}")
        out = [f'<path d="{"".join(ticks)}" stroke="{TEXT_4}" stroke-opacity=".7"/>']
        starts = [(c, day["date"]) for c, wk in enumerate(d.weeks) for day in wk if day["date"].day == 1]
        mt = []
        for c, _ in starts:
            a = d.edge(c)
            x0, y0 = pt(R_OUT + 1, a)
            x1, y1 = pt(R_RIM + 5, a)
            mt.append(f"M{f1(x0)} {f1(y0)}L{f1(x1)} {f1(y1)}")
        if mt:
            out.append(f'<path d="{"".join(mt)}" stroke="{LINE_2}"/>')
        first = d.weeks[0][0]["date"]
        edges = ([] if (starts and starts[0][0] == 0 and first.day == 1) else [(0, first)]) + starts
        spans = []
        for i, (c, dt) in enumerate(edges):
            c_end = edges[i + 1][0] if i + 1 < len(edges) else d.ncol
            if c_end > c:
                spans.append((d.edge(c), d.edge(c_end), dt))
        names = [mon(dt) for _, _, dt in spans]
        labels = []
        for (a0, a1, dt), nm in zip(spans, names):
            text = nm if names.count(nm) == 1 else f"{nm} ’{dt.year % 100:02d}"
            hw = math.degrees(width(text, MONO, LBL, track(LBL, 0.14)) / 2 / R_LBL)
            if a1 - a0 < max(1.6 * d.U, hw):  # too short a sliver of a month to name
                continue
            labels.append([(a0 + a1) / 2, hw, text])
        # keep labels inside the year (not across the seam) and apart from each other
        lo, hi = d.edge(0) - 0.6 * d.U, d.edge(d.ncol) + 0.6 * d.U
        for lab in labels:
            lab[0] = min(max(lab[0], lo + lab[1]), hi - lab[1])
        keep = []
        for lab in labels:
            if keep and lab[0] - lab[1] < keep[-1][0] + keep[-1][1] + 2.5:
                continue
            keep.append(lab)
        self.month_labels = [(a, text) for a, _, text in keep]
        return "".join(out)

    def labels(self) -> str:
        return "".join(self.curved(text, a, R_LBL, fill=TEXT_3) for a, text in self.month_labels)

    def curved(self, text: str, a: float, r: float, *, fill: str, face: str = MONO, size: float = LBL,
               em: float = 0.14, attrs: str = "") -> str:
        """Text centred on angle `a` along the circle r: clockwise (tops outward, so the
        left side reads bottom-to-top), except across the bottom where it flips upright."""
        doc = self.doc
        cap = fonts.metrics(face, size)[2]
        aa = a % 360
        if 128 < aa < 232:
            d = arc_ccw(r + cap / 2, a + 70, a - 70)
        else:
            d = arc(r - cap / 2, a - 70, a + 70)
        pid = doc.uid("cp")
        doc.defs(f'<path id="{pid}" d="{d}"/>')
        fam = doc.font(face, text)
        return (
            f'<text{attrs} font-family="{esc(fam)}" font-size="{n(size)}" fill="{fill}" '
            f'letter-spacing="{n(track(size, em))}">'
            f'<textPath href="#{pid}" startOffset="50%" text-anchor="middle">{esc(text)}</textPath></text>'
        )

    def weekday_scale(self) -> str:
        """M / W / F on rings 1, 3, 5, tucked into the seam beside the resting arm, on
        the side away from the boss; they step aside while a seam-side boss is locked."""
        d = self.dial
        side = 1
        near = False
        if self.boss:
            bc = self.boss[0]
            if bc < 4:
                side = -1
            near = bc < 4 or bc > d.ncol - 5
        a = side * 0.74 * d.U
        g = []
        for w, ch in ((1, "M"), (3, "W"), (5, "F")):
            x, y = pt(d.rmid(w), a)
            g.append(self.doc.text(x, y + CAP / 2, ch, face=MONO, size=LBL, fill=TEXT_4, anchor="middle"))
        cls = ""
        if near:
            c = self.clock
            cls = f' class="{self.anim([(0, "opacity:1"), (c.t_slow, "opacity:1"), (c.t_slow + .25, "opacity:0"), (self.tl + 1.4, "opacity:0"), (self.tl + 1.8, "opacity:1"), (T, "opacity:1")])}"'
        return f'<g{cls}>{"".join(g)}</g>'

    def lit(self) -> str:
        """Active days, one group per spoke: lit (static), dropped to ghosts by the
        rewinding arm, re-lit as the sweep acquires them."""
        d, anim = self.dial, self.anim
        by_col: dict[int, list[dict]] = {}
        for c, day in self.active:
            by_col.setdefault(c, []).append(day)
        lit, flare, pings = [], [], []
        many = len(self.active) > 180
        for c, days in sorted(by_col.items()):
            t, r = self.acq[c], self.rw[c]
            k = anim([(0, "opacity:1"), (r, "opacity:1"), (r + 0.1, f"opacity:{GHOST}"),
                      (t, f"opacity:{GHOST}"), (t + 0.07, "opacity:1"), (T, "opacity:1")])
            cells = "".join(f'<path d="{d.cell(c, day["weekday"])}" stroke="{LEVELS[day["level"]]}"/>' for day in days)
            lit.append(f'<g class="{k}">{cells}</g>')
            v = LAP0 + LAP * d.phi(c) / 360
            fk = anim([(0, "opacity:0"), (t - 0.001, "opacity:0"), (t, "opacity:.95"), (t + 0.9, "opacity:0"),
                       (v, "opacity:0"), (v + 0.06, "opacity:.75"), (v + 0.5, "opacity:0"), (T, "opacity:0")], "ease-out")
            flare.append(f'<g class="{fk}" opacity="0">'
                         + "".join(f'<path d="{d.cell(c, day["weekday"])}"/>' for day in days) + "</g>")
            rings = []
            for day in days:
                if many and day["level"] < 3:
                    continue  # a full year pings only its brighter days
                x, y = d.centre(c, day["weekday"])
                rings.append(f'<circle class="pg" cx="{f1(x)}" cy="{f1(y)}" r="{n(3 + day["level"] * .5)}" opacity="0"/>')
            if rings:
                pings.append(f'<g style="--d:{t - T:.2f}s">{"".join(rings)}</g>')
        self.doc.css(
            "@keyframes pg{0%{opacity:0;transform:scale(.5);stroke:#fdca8a}.5%{opacity:1}"
            f"6.5%{{opacity:0;transform:scale(3.4);stroke:{OK}}}100%{{opacity:0;transform:scale(3.4)}}}}",
            f".pg{{transform-box:fill-box;transform-origin:center;animation:pg {DUR} ease-out var(--d) infinite}}",
        )
        self._flare = f'<g stroke="{EMBER_HI}" stroke-width="{n(CELL_W)}">{"".join(flare)}</g>'
        self._pings = f'<g stroke="{EMBER}" stroke-width="1.1">{"".join(pings)}</g>'
        return f'<g stroke-width="{n(CELL_W)}">{"".join(lit)}</g>'

    def pops(self) -> str:
        """+N over the other top days as the arm acquires them, drifting outward."""
        doc, d = self.doc, self.dial
        boss_date = self.boss[1]["date"] if self.boss else None
        out = []
        for c, day in self.top:
            if day["date"] == boss_date or self.boss_busy(self.acq[c], self.acq[c] + 1.0):
                continue
            a = d.phi(c)
            r = d.rmid(day["weekday"])
            sgn = 1 if r + 15 + 9 <= R_RIM - 2 else -1  # drift outward unless that leaves the tiles
            x, y = pt(r + sgn * 15, a)
            ux, uy = sgn * math.sin(math.radians(a)), -sgn * math.cos(math.radians(a))
            out.append(doc.text(
                x, y + 4, f"+{day['count']:,}", face=MONO_B, size=11.5, fill=TEXT_1, anchor="middle",
                attrs=f'class="pq" style="--d:{self.acq[c] - T:.2f}s;--x:{f1(ux * 9)}px;--y:{f1(uy * 9)}px" '
                      f'opacity="0" stroke="{BG_0}" stroke-width="3" paint-order="stroke"',
            ))
        if out:
            doc.css(
                "@keyframes pq{0%{opacity:0;transform:none}.8%{opacity:1}"
                "5.5%{opacity:1;transform:translate(var(--x),var(--y))}7%,100%{opacity:0;transform:translate(var(--x),var(--y))}}",
                f".pq{{animation:pq {DUR} cubic-bezier(.2,.7,.3,1) var(--d) infinite}}",
            )
        return "".join(out)

    def combo_events(self) -> list[tuple[float, int]]:
        """(time, run length) for the hub's COMBO flashes: clear of the boss fight, of each
        other and of the end card."""
        out: list[tuple[float, int]] = []
        for t, ln, _ in self.combos():
            if self.boss_busy(t - 0.2, t + 1.0) or t + 1.0 > CARD_IN:
                continue
            if out and t - out[-1][0] < 0.95:
                t = out[-1][0] + 0.95  # queue behind the previous flash
                if self.boss_busy(t - 0.2, t + 1.0) or t + 1.0 > CARD_IN:
                    continue
            out.append((t, ln))
        return out

    def arm_frames(self) -> list[tuple[float, float]]:
        c = self.clock
        fr: list[tuple[float, float]] = []
        if self.active:
            fr += [(0, 360.0), (R0, 360.0)]
            fr += [(R0 + WHIP * i / 10, whip_angle(R0 + WHIP * i / 10)) for i in range(1, 11)]
        else:
            fr += [(0, 0.0)]
        fr += [(T_S, 0.0)] + [(t, c.angle(t)) for t in c.samples()] + [(T_E, 360.0), (T, 360.0)]
        return fr

    def trail(self) -> str:
        """Phosphor trail behind the arm (stacked translucent wedges, no blur), and a
        mirrored one for the counter-clockwise rewind."""
        anim = self.anim

        def wedges(sign: int, k_n: int, step: float) -> str:
            out = []
            r2 = R_OUT + 2
            for k in range(1, k_n + 1):
                a0 = sign * k * step
                x0, y0 = pt(R_HOLE, a0)
                x1, y1 = pt(r2, a0)
                x2, y2 = pt(r2, 0)
                x3, y3 = pt(R_HOLE, 0)
                sw = 1 if sign < 0 else 0
                out.append(
                    f'<path d="M{f1(x0)} {f1(y0)}L{f1(x1)} {f1(y1)}A{n(r2)} {n(r2)} 0 0 {sw} {f1(x2)} {f1(y2)}'
                    f'L{f1(x3)} {f1(y3)}A{n(R_HOLE)} {n(R_HOLE)} 0 0 {1 - sw} {f1(x0)} {f1(y0)}Z"/>'
                )
            return "".join(out)

        c = self.clock
        fr = [(0, "opacity:0"), (T_S, "opacity:0"), (T_S + 0.3, "opacity:1")]
        if c.tb is not None:
            fr += [(c.t_slow, "opacity:1"), (c.tb, "opacity:.25"), (c.tb + c.hold, "opacity:.25"),
                   (c.t_acc, "opacity:1")]
        fr += [(T_E - 0.1, "opacity:1"), (T_E + 0.5, "opacity:0"), (T, "opacity:0")]
        k = anim(fr)
        out = f'<g class="{k}" opacity="0"><g class="arm" fill="{SIGNAL}" fill-opacity=".02">{wedges(-1, 12, 3.4)}</g></g>'
        if self.active:
            kw = anim([(0, "opacity:0"), (R0, "opacity:0"), (R0 + 0.1, "opacity:1"), (R0 + WHIP - 0.05, "opacity:1"),
                       (R0 + WHIP + 0.15, "opacity:0"), (T, "opacity:0")])
            out += (f'<g class="{kw}" opacity="0"><g class="arm" fill="{SIGNAL}" fill-opacity=".03">'
                    f'{wedges(1, 10, 4.2)}</g></g>')
        return out

    def arm(self) -> str:
        doc = self.doc
        doc.defs(
            f'<linearGradient id="beam" gradientUnits="userSpaceOnUse" x1="0" y1="{n(CY - R_HOLE)}" x2="0" y2="{n(CY - R_RIM)}">'
            f'<stop offset="0" stop-color="{SIGNAL}" stop-opacity=".15"/>'
            f'<stop offset=".7" stop-color="{SIGNAL}" stop-opacity=".85"/>'
            f'<stop offset="1" stop-color="{SIGNAL_HI}"/></linearGradient>'
            f'<radialGradient id="tip"><stop offset="0" stop-color="{SIGNAL}" stop-opacity=".7"/>'
            f'<stop offset="1" stop-color="{SIGNAL}" stop-opacity="0"/></radialGradient>'
        )
        doc.css(
            keyframes("arm", [(t, f"transform:rotate({f1(a)}deg)") for t, a in self.arm_frames()]),
            f".arm{{transform-origin:{n(CX)}px {n(CY)}px;animation:arm {DUR} linear infinite}}",
        )
        y0, y1 = CY - R_HOLE + 2, CY - R_RIM - 6
        return (
            f'<g class="arm">'
            f'<path d="M{n(CX)} {n(y0)}V{n(y1)}" stroke="{SIGNAL}" stroke-opacity=".14" stroke-width="5" stroke-linecap="round"/>'
            f'<path d="M{n(CX)} {n(y0)}V{n(y1)}" stroke="url(#beam)" stroke-width="1.4" stroke-linecap="round"/>'
            f'<circle cx="{n(CX)}" cy="{n(CY - R_RIM)}" r="8" fill="url(#tip)"/>'
            f'<circle cx="{n(CX)}" cy="{n(CY - R_RIM)}" r="2.1" fill="{SIGNAL_HI}"/>'
            "</g>"
        )

    def cleared(self) -> str:
        """OK-green rim: full when cleared, retracts under the rewinding arm, drawn
        back in behind the sweeping one."""
        if not self.active:
            return ""
        d, c = self.dial, self.clock
        a0, a1 = d.edge(0), d.edge(d.ncol)
        length = 2 * math.pi * R_RIM * (a1 - a0) / 360

        def off(ang: float) -> str:
            k = min(1.0, max(0.0, (ang - a0) / (a1 - a0)))
            return f"stroke-dashoffset:{f1(length * (1 - k))}px"

        fr = [(t, off(a)) for t, a in self.arm_frames()]
        fr += [(c.at(a0), off(a0)), (c.at(a1), off(a1))]
        fr.sort(key=lambda x: x[0])
        k = self.anim(fr)
        return (
            f'<path class="{k}" d="{arc(R_RIM, a0, a1)}" stroke="{OK}" stroke-width="1.8" '
            f'stroke-dasharray="{f1(length)} {f1(length)}" stroke-dashoffset="0"/>'
        )

    def today(self) -> str:
        d = self.dial
        day = d.weeks[-1][-1]
        x, y = d.centre(d.ncol - 1, day["weekday"])
        self.doc.css(
            "@keyframes rp{0%{opacity:.8;transform:scale(1)}70%,100%{opacity:0;transform:scale(2.1)}}",
            ".rp{transform-box:fill-box;transform-origin:center;animation:rp 3.6s ease-out infinite}",
        )
        return (
            f'<circle cx="{f1(x)}" cy="{f1(y)}" r="8" stroke="{EMBER}" stroke-width="1.2"/>'
            f'<circle class="rp" cx="{f1(x)}" cy="{f1(y)}" r="8" stroke="{EMBER_HI}" stroke-width="1" opacity="0"/>'
        )

    # -- the boss -----------------------------------------------------------------
    def boss_fx(self) -> tuple[str, str, str]:
        """(under the labels: rim mark + white-hot tile, the bezel tag, over everything)."""
        if not self.boss:
            return "", "", ""
        doc, d, c, anim = self.doc, self.dial, self.clock, self.anim
        bc, day = self.boss
        w = day["weekday"]
        phi = d.phi(bc)
        bx, by = d.centre(bc, w)
        ts, ta, tl = c.t_slow, c.tb, self.tl
        ux, uy = math.sin(math.radians(phi)), -math.cos(math.radians(phi))

        def vis(frames_mid: list[tuple[float, str]], on: str = "opacity:1", off: str = "opacity:0"):
            return [(0, on), (R0, on), (R0 + 0.2, off)] + frames_mid + [(T, on)]

        # white-hot tile: flickers while charging, flashes on lock, settles
        wh = anim([(0, "opacity:0"), (ta, "opacity:0"), (ta + 0.08, "opacity:.55"), (ta + 0.16, "opacity:.1"),
                   (ta + 0.28, "opacity:.7"), (ta + 0.38, "opacity:.15"), (tl - 0.06, "opacity:.35"),
                   (tl, "opacity:1"), (tl + 0.6, "opacity:0"), (T, "opacity:0")], "ease-out")
        under = (
            f'<path class="{wh}" d="{d.cell(bc, w)}" stroke="{WHITE_HOT}" stroke-width="{n(CELL_W)}" opacity="0"/>'
        )

        # rim mark at the boss spoke
        h = d.U / 2
        rm = anim(vis([(tl, "opacity:0"), (tl + 0.15, "opacity:1")]))
        under += f'<path class="{rm}" d="{arc(R_RIM, phi - h, phi + h)}" stroke="{EMBER}" stroke-width="3"/>'

        # the BOSS tag rides the bezel ring (own band: the month labels stay)
        tag = f"BOSS {day['count']:,} · {md(day['date'])}"
        tsz = 11.0
        tw = width(tag, MONO_B, tsz, track(tsz, 0.1))
        half = math.degrees(tw / 2 / R_TAG) + 2.2
        tg = anim(vis([(tl + 0.2, "opacity:0"), (tl + 0.45, "opacity:1")]))
        tagsvg = (
            f'<g class="{tg}">'
            f'<path d="{arc(R_TAG, phi - half, phi + half)}" stroke="{BG_0}" stroke-width="14"/>'
            + "".join(
                f'<path d="M{f1(pt(R_TAG - 5, a)[0])} {f1(pt(R_TAG - 5, a)[1])}L{f1(pt(R_TAG + 5, a)[0])} '
                f'{f1(pt(R_TAG + 5, a)[1])}" stroke="{EMBER}" stroke-opacity=".7"/>'
                for a in (phi - half, phi + half)
            )
            + self.curved(tag, phi, R_TAG, fill=EMBER, face=MONO_B, size=tsz, em=0.1)
            + "</g>"
        )

        # lock lines converge on the boss during the approach (clipped to the disc)
        doc.defs(f'<clipPath id="dclip"><circle cx="{n(CX)}" cy="{n(CY)}" r="{n(R_RIM)}"/></clipPath>')
        off = 40
        lines = []
        for dx, dy in ((0, -off), (0, off), (-off, 0), (off, 0)):
            ln = anim([(0, f"opacity:0;transform:translate({dx}px,{dy}px)"), (ts, f"opacity:0;transform:translate({dx}px,{dy}px)"),
                       (ts + 0.25, f"opacity:.7;transform:translate({f1(dx * .6)}px,{f1(dy * .6)}px)"),
                       (tl, "opacity:.8;transform:none"), (tl + 0.08, "opacity:1;transform:none"),
                       (tl + 0.6, "opacity:0;transform:none"), (T, "opacity:0;transform:none")],
                      "cubic-bezier(.3,.6,.3,1)")
            if dx == 0:
                p = f"M{n(CX - R_RIM)} {f1(by)}H{n(CX + R_RIM)}"
            else:
                p = f"M{f1(bx)} {n(CY - R_RIM)}V{n(CY + R_RIM)}"
            lines.append(f'<path class="{ln}" d="{p}" opacity="0"/>')
        lock = (f'<g clip-path="url(#dclip)" stroke="{EMBER}" stroke-width=".8" stroke-dasharray="3 3">'
                f'{"".join(lines)}</g>')

        # the beam: light runs up the boss spoke from the hub to the rim
        doc.defs(
            f'<linearGradient id="bmg" gradientUnits="userSpaceOnUse" x1="0" y1="{n(CY - R_HOLE)}" x2="0" y2="{n(CY - R_RIM)}">'
            f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".15"/>'
            f'<stop offset=".6" stop-color="{EMBER_HI}" stop-opacity=".8"/>'
            f'<stop offset="1" stop-color="{WHITE_HOT}"/></linearGradient>'
        )

        def wedge(hw: float) -> str:
            r0, r1 = R_HOLE, R_RIM
            return (f"M{f1(CX - hw * .45)} {f1(CY - r0)}L{f1(CX - hw)} {f1(CY - r1)}"
                    f"L{f1(CX + hw)} {f1(CY - r1)}L{f1(CX + hw * .45)} {f1(CY - r0)}Z")

        bm = anim([(0, "opacity:0;transform:scaleY(0)"), (tl - 0.01, "opacity:0;transform:scaleY(0)"),
                   (tl, "opacity:1;transform:scaleY(.05)"), (tl + 0.13, "opacity:1;transform:none"),
                   (tl + 0.75, "opacity:0;transform:none"), (T, "opacity:0;transform:none")],
                  "cubic-bezier(.2,.7,.3,1)", origin="50% 100%")
        beam = (
            f'<g transform="rotate({f1(phi)} {n(CX)} {n(CY)})"><g class="{bm}" opacity="0" fill="url(#bmg)">'
            f'<path d="{wedge(11)}" opacity=".28"/><path d="{wedge(3.2)}"/></g></g>'
        )

        # bloom + shock rings + sparks + "+N" at the moment of lock
        doc.defs(
            f'<radialGradient id="bloom"><stop offset="0" stop-color="{WHITE_HOT}" stop-opacity=".95"/>'
            f'<stop offset=".25" stop-color="{EMBER_HI}" stop-opacity=".6"/>'
            f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        )
        bl = anim([(0, "opacity:0;transform:scale(.2)"), (tl, "opacity:0;transform:scale(.2)"),
                   (tl + 0.07, "opacity:1;transform:scale(.8)"), (tl + 1.0, "opacity:0;transform:scale(1.5)"),
                   (T, "opacity:0;transform:scale(1.5)")], "cubic-bezier(.2,.7,.3,1)", origin="center")
        sh = anim([(0, "opacity:0;transform:scale(1)"), (tl, "opacity:0;transform:scale(1)"),
                   (tl + 0.04, "opacity:1;transform:scale(1.4)"), (tl + 0.9, "opacity:0;transform:scale(7)"),
                   (T, "opacity:0;transform:scale(7)")], "cubic-bezier(.1,.6,.3,1)", origin="center")
        sh2 = anim([(0, "opacity:0;transform:scale(1)"), (tl + 0.15, "opacity:0;transform:scale(1)"),
                    (tl + 0.2, "opacity:.9;transform:scale(1.4)"), (tl + 1.25, "opacity:0;transform:scale(11)"),
                    (T, "opacity:0;transform:scale(11)")], "cubic-bezier(.1,.6,.3,1)", origin="center")
        self.doc.css(
            keyframes("spk", [(0, "opacity:0;transform:none"), (tl, "opacity:0;transform:none"), (tl + 0.04, "opacity:1"),
                              (tl + 0.85, "opacity:0;transform:translate(var(--x),var(--y))"),
                              (T, "opacity:0;transform:translate(var(--x),var(--y))")]),
            f".spk{{animation:spk {DUR} cubic-bezier(.1,.7,.3,1) infinite}}",
        )
        rnd = seeded(2722)
        debris = []
        for i in range(16):
            ang = i / 16 * 2 * math.pi + rnd() * 0.3
            dist = 26 + rnd() * 34
            debris.append(
                f'<circle class="spk" style="--x:{f1(math.cos(ang) * dist)}px;--y:{f1(math.sin(ang) * dist)}px" '
                f'cx="{f1(bx)}" cy="{f1(by)}" r="{n(1.2 + (i % 3) * .4)}" fill="{EMBER_HI if i % 4 else OK}" opacity="0"/>'
            )
        # +N pops along the radius, clear of the reticle; it drifts outward unless that
        # would carry it off the tiles onto the month labels / bezel tag, then inward
        rb = d.rmid(w)
        sgn = 1 if rb + 31 + 8 <= R_OUT else -1
        px, py = pt(rb + sgn * 31, phi)
        dx, dy = sgn * ux, sgn * uy
        pp = anim([(0, "opacity:0;transform:none"), (tl, "opacity:0;transform:none"),
                   (tl + 0.1, "opacity:1;transform:scale(1.12)"), (tl + 0.25, "opacity:1;transform:none"),
                   (tl + 1.1, f"opacity:1;transform:translate({f1(dx * 7)}px,{f1(dy * 7)}px)"),
                   (tl + 1.35, f"opacity:0;transform:translate({f1(dx * 9)}px,{f1(dy * 9)}px)"),
                   (T, "opacity:0;transform:none")], "ease-out", origin="center")
        pop = doc.text(px, py + 7, f"+{day['count']:,}", face=NUMF, size=21, fill=EMBER_HI, anchor="middle",
                       attrs=f'class="{pp}" opacity="0" stroke="{BG_0}" stroke-width="3.5" paint-order="stroke"')
        # the whole disc catches the flash for a moment (one flat circle, no blur)
        fl = anim([(0, "opacity:0"), (tl, "opacity:0"), (tl + 0.04, "opacity:.08"), (tl + 0.36, "opacity:0"),
                   (T, "opacity:0")], "ease-out")
        burst = (
            f'<circle class="{fl}" cx="{n(CX)}" cy="{n(CY)}" r="{n(R_RIM)}" fill="{EMBER_HI}" opacity="0"/>'
            f'<circle class="{bl}" cx="{f1(bx)}" cy="{f1(by)}" r="56" fill="url(#bloom)" opacity="0"/>'
            f'<circle class="{sh}" cx="{f1(bx)}" cy="{f1(by)}" r="8" stroke="{EMBER_HI}" stroke-width="1.6" '
            f'vector-effect="non-scaling-stroke" opacity="0"/>'
            f'<circle class="{sh2}" cx="{f1(bx)}" cy="{f1(by)}" r="8" stroke="{OK}" stroke-width="1.2" '
            f'vector-effect="non-scaling-stroke" opacity="0"/>'
            + "".join(debris)
        )

        # the reticle: brackets + cardinal ticks close in during the approach; a dashed
        # ember orbit while hunting, a solid green ring once the boss is cleared
        k, a = 12.5, 5
        br = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, y0 = bx + sx * k, by + sy * k
                br.append(f"M{f1(x0 - sx * a)} {f1(y0)}H{f1(x0)}V{f1(y0 - sy * a)}")
        tk = (
            f"M{f1(bx)} {f1(by - 15)}V{f1(by - 21)}M{f1(bx)} {f1(by + 15)}V{f1(by + 21)}"
            f"M{f1(bx - 15)} {f1(by)}H{f1(bx - 21)}M{f1(bx + 15)} {f1(by)}H{f1(bx + 21)}"
        )
        rt = anim([
            (0, "opacity:1;transform:none"), (R0, "opacity:1;transform:none"),
            (R0 + 0.2, "opacity:0;transform:none"), (R0 + 0.21, "opacity:0;transform:scale(2.6) rotate(-70deg)"),
            (ts, "opacity:0;transform:scale(2.6) rotate(-70deg)"),
            (ts + 0.3, "opacity:.8;transform:scale(1.9) rotate(-40deg)"),
            (tl - 0.02, "opacity:1;transform:none"),
            (tl + 0.08, "opacity:.35;transform:none"), (tl + 0.16, "opacity:1;transform:none"),
            (tl + 0.24, "opacity:.35;transform:none"), (tl + 0.32, "opacity:1;transform:none"),
            (T, "opacity:1;transform:none"),
        ], "cubic-bezier(.2,.8,.3,1)", origin="center")
        hunt = anim([(0, "opacity:0"), (ts, "opacity:0"), (ts + 0.3, "opacity:.8"), (tl + 0.45, "opacity:.8"),
                     (tl + 0.65, "opacity:0"), (T, "opacity:0")])
        won = anim(vis([(tl + 0.45, "opacity:0"), (tl + 0.7, "opacity:1")]))
        self.doc.css(
            "@keyframes orb{to{transform:rotate(90deg)}}",
            ".orb{transform-box:fill-box;transform-origin:center;animation:orb 4s linear infinite}",
        )
        reticle = (
            f'<g class="{rt}">'
            f'<circle cx="{f1(bx)}" cy="{f1(by)}" r="26" fill="none" stroke="none"/>'
            f'<g class="{hunt}" opacity="0"><circle class="orb" cx="{f1(bx)}" cy="{f1(by)}" r="18" stroke="{EMBER}" '
            f'stroke-opacity=".75" stroke-width="1" stroke-dasharray="6.07 3.35"/></g>'
            f'<circle class="{won}" cx="{f1(bx)}" cy="{f1(by)}" r="18" stroke="{OK}" stroke-width="1.3"/>'
            f'<path d="{"".join(br)}" stroke="{EMBER_HI}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{tk}" stroke="{EMBER}" stroke-width="1.2" stroke-linecap="round"/>'
            "</g>"
        )
        over = lock + beam + burst + reticle + pop
        return under, tagsvg, over

    def shake(self) -> str:
        if not self.boss:
            return ""
        tl = self.tl
        k = self.anim([(0, "transform:none"), (tl, "transform:none"), (tl + 0.04, "transform:translate(2.2px,-1.6px)"),
                       (tl + 0.08, "transform:translate(-2px,1.4px)"), (tl + 0.12, "transform:translate(1.4px,1.2px)"),
                       (tl + 0.17, "transform:translate(-1px,-.8px)"), (tl + 0.24, "transform:none"), (T, "transform:none")])
        return f' class="{k}"'

    # -- intro + outro ------------------------------------------------------------
    def waves(self) -> str:
        anim = self.anim
        k = R_RIM / R_HOLE
        out = []
        if self.active:
            boot = anim([(0, "opacity:0;transform:none"), (T_BOOT, "opacity:0;transform:none"),
                         (T_BOOT + 0.08, "opacity:1;transform:none"), (T_S - 0.02, f"opacity:0;transform:scale({k:.3f})"),
                         (T, f"opacity:0;transform:scale({k:.3f})")], "cubic-bezier(.3,.6,.4,1)", origin="center")
            out.append(f'<circle class="{boot}" cx="{n(CX)}" cy="{n(CY)}" r="{n(R_HOLE)}" stroke="{SIGNAL}" '
                       f'stroke-width="1.8" vector-effect="non-scaling-stroke" opacity="0"/>')
            self.doc.defs(
                '<radialGradient id="band" cx=".5" cy=".5" r=".5">'
                f'<stop offset=".62" stop-color="{OK}" stop-opacity="0"/>'
                f'<stop offset=".93" stop-color="{OK}" stop-opacity=".2"/>'
                f'<stop offset="1" stop-color="{OK}" stop-opacity="0"/></radialGradient>'
            )
            kb = R_HOLE / R_RIM
            cb = anim([(0, f"opacity:0;transform:scale({kb:.3f})"), (T_E, f"opacity:0;transform:scale({kb:.3f})"),
                       (T_E + 0.06, f"opacity:1;transform:scale({kb + .02:.3f})"),
                       (T_E + 0.75, "opacity:0;transform:scale(1.03)"), (T, "opacity:0;transform:scale(1.03)")],
                      "cubic-bezier(.2,.6,.3,1)", origin="center")
            cw = anim([(0, "opacity:0;transform:none"), (T_E, "opacity:0;transform:none"),
                       (T_E + 0.06, "opacity:.95;transform:scale(1.02)"),
                       (T_E + 0.75, f"opacity:0;transform:scale({k:.3f})"), (T, f"opacity:0;transform:scale({k:.3f})")],
                      "cubic-bezier(.2,.6,.3,1)", origin="center")
            rf = anim([(0, "opacity:0"), (T_E + 0.5, "opacity:0"), (T_E + 0.75, "opacity:.5"),
                       (T_E + 1.9, "opacity:0"), (T, "opacity:0")], "ease-out")
            out.append(f'<circle class="{cb}" cx="{n(CX)}" cy="{n(CY)}" r="{n(R_RIM)}" fill="url(#band)" opacity="0"/>')
            out.append(
                f'<circle class="{cw}" cx="{n(CX)}" cy="{n(CY)}" r="{n(R_HOLE)}" stroke="{OK}" stroke-width="2" '
                f'vector-effect="non-scaling-stroke" opacity="0"/>'
                f'<circle class="{rf}" cx="{n(CX)}" cy="{n(CY)}" r="{n(R_RIM)}" stroke="{OK}" stroke-width="7" '
                f'stroke-opacity=".35" opacity="0"/>'
            )
        return "".join(out)

    def hub(self, series) -> str:
        doc, s, anim = self.doc, self.s, self.anim
        total = s["total"]
        txt = f"{total:,}"
        size = 40.0
        while size > 26 and width(txt, NUMF, size) > 112:
            size -= 1
        y = CY + 13
        out = []
        odo, _ = odometer(doc, anim, series["score"], total, x=CX, y=y, size=size, anchor="middle",
                          top="#eef0f3", bot="#a3a7af", lead="#2c2f36")
        out.append(odo)
        if not self.active:
            out.append(mono(doc, CX, CY - 27, "Score", anchor="middle", em=0.16))
            out.append(mono(doc, CX, CY + 36, "No signals yet", fill=CAPTION, anchor="middle", em=0.12))
            return "".join(out)
        # card flip: the old caption leaves before the new one arrives (never both at once)
        out_fr = [(CARD_IN, "opacity:1;transform:none"), (CARD_IN + 0.18, "opacity:0;transform:translateY(-3px)"),
                  (CARD_OUT + 0.12, "opacity:0;transform:translateY(3px)"), (CARD_OUT + 0.4, "opacity:1;transform:none")]
        c1 = anim([(0, "opacity:1;transform:none")] + out_fr + [(T, "opacity:1;transform:none")], "ease-out")
        c2 = anim([(0, "opacity:0;transform:translateY(3px)"), (CARD_IN + 0.16, "opacity:0;transform:translateY(3px)"),
                   (CARD_IN + 0.45, "opacity:1;transform:none"), (CARD_OUT, "opacity:1;transform:none"),
                   (CARD_OUT + 0.18, "opacity:0;transform:translateY(-3px)"), (T, "opacity:0;transform:translateY(3px)")],
                  "ease-out")
        # COMBO xN flashes take the caption's place under the rolling score
        combos = self.combo_events()
        cap_fr = [(0, "opacity:1;transform:none")]
        wins: list[list[float]] = []
        for t, _ in combos:
            if wins and t - wins[-1][1] < 0.25:
                wins[-1][1] = t + 0.86  # back-to-back flashes: the caption stays away
            else:
                wins.append([t, t + 0.86])
        for a, b in wins:
            cap_fr += [(a, "opacity:1;transform:none"), (a + 0.08, "opacity:0;transform:none"),
                       (b, "opacity:0;transform:none"), (b + 0.14, "opacity:1;transform:none")]
        c3 = anim(cap_fr + out_fr + [(T, "opacity:1;transform:none")], "ease-out")
        out.append(f'<g class="{c1}">{mono(doc, CX, CY - 27, "Score", anchor="middle", em=0.16)}</g>')
        out.append(f'<g class="{c3}">{mono(doc, CX, CY + 36, "Contributions", fill=CAPTION, anchor="middle", em=0.12)}</g>')
        out.append(
            f'<g class="{c2}" opacity="0">{mono(doc, CX, CY - 27, "Year cleared", fill=OK, face=MONO_B, anchor="middle", em=0.14)}'
            f'{mono(doc, CX, CY + 36, "Signals", fill=OK, anchor="middle", em=0.16)}</g>'
        )
        for t, ln in combos:
            num = f"×{ln:,}"
            lw = width("COMBO ", MONO, LBL, track(LBL, 0.12))
            nw = width(num, MONO_B, 11.5, track(11.5, 0.04))
            cw, ch = lw + nw + 18, 20
            bx, by = CX - cw / 2, CY + 32 - ch / 2
            out.append(
                f'<g class="cbo" style="--d:{t - T:.2f}s" opacity="0">'
                f'<rect x="{f1(bx)}" y="{f1(by)}" width="{f1(cw)}" height="{ch}" rx="4" fill="{SIGNAL}" '
                f'fill-opacity=".08" stroke="{SIGNAL}" stroke-opacity=".6"/>'
                + doc.runs(bx + 9, CY + 32 + CAP / 2, [
                    {"text": "COMBO ", "face": MONO, "size": LBL, "fill": TEXT_2, "ls": track(LBL, 0.12)},
                    {"text": num, "face": MONO_B, "size": 11.5, "fill": SIGNAL, "ls": track(11.5, 0.04)},
                ])
                + "</g>"
            )
        if combos:
            doc.css(
                "@keyframes cbo{0%{opacity:0;transform:scale(.7)}.5%{opacity:1;transform:scale(1.12)}"
                "1.2%{opacity:1;transform:none}4.3%{opacity:1;transform:none}4.8%,100%{opacity:0;transform:none}}",
                f".cbo{{transform-box:fill-box;transform-origin:center;animation:cbo {DUR} ease-out var(--d) infinite}}",
            )
        # end-card halo: a recap of the run's real values circles the hub while the card is up
        rp = R_HOLE - 12  # baseline radius; glyphs stand outward, clear of the card's label
        parts = [("HI-SCORE ", False), (f"{s['best_day']['count']:,}", True), (" · COMBO ", False),
                 (f"{s['longest']:,}", True), (" · STREAK ", False), (f"{s['current']:,}", True), (" · ", False)]
        ring = "".join(t for t, _ in parts)
        circ = 2 * math.pi * rp
        ls = (circ - width(ring, MONO, LBL)) / len(ring)
        self.doc.defs(f'<path id="hring" d="{circle_d(rp)}"/>')
        fam = doc.font(MONO, ring)
        spans = "".join(f'<tspan fill="{TEXT_1 if hot else OK}">{esc(t)}</tspan>' for t, hot in parts)
        hr = anim([(0, "opacity:0"), (CARD_IN + 0.4, "opacity:0"), (CARD_IN + 1.0, "opacity:.8"),
                   (CARD_OUT - 0.3, "opacity:.8"), (CARD_OUT + 0.05, "opacity:0"), (T, "opacity:0")])
        self.doc.css("@keyframes hspin{to{transform:rotate(-360deg)}}",
                     f".hspin{{transform-origin:{n(CX)}px {n(CY)}px;animation:hspin {DUR} linear infinite}}")
        out.append(
            f'<g class="{hr}" opacity="0"><g class="hspin"><text font-family="{esc(fam)}" font-size="{n(LBL)}" '
            f'letter-spacing="{n(round(ls, 2))}"><textPath href="#hring">{spans}</textPath></text></g></g>'
        )
        return "".join(out)

    def render(self, series) -> str:
        under, tag, over = self.boss_fx()
        rim = self.rim()
        lit = self.lit()
        return (
            f'<g{self.shake()}>'
            + self.backplate()
            + self.tiles()
            + self.trail()
            + lit
            + self._flare
            + under
            + rim
            + self.cleared()
            + self.labels()
            + tag
            + self.weekday_scale()
            + self.today()
            + self.arm()
            + self._pings
            + self.waves()
            + self.pops()
            + over
            + self.hub(series)
            + "</g>"
        )


# ---------------------------------------------------------------------------
# side panels
# ---------------------------------------------------------------------------
def caption_fade(anim: Anim, at: float) -> str:
    """Hidden through the rewind, shown once its counter has reached its final value."""
    return anim([(0, "opacity:1"), (R0, "opacity:1"), (R0 + 0.12, "opacity:0"), (at, "opacity:0"),
                 (at + 0.3, "opacity:1"), (T, "opacity:1")])


def hud_row(doc: Doc, anim: Anim, y: float, label: str, series, final: int, caps: list[str], *,
            cap_at: float | None, ember: bool = False, unit: bool = False) -> str:
    top, bot = ("#fdd6a4", EMBER) if ember else ("#eef0f3", "#a3a7af")
    uw = width("days", "sans-400", 15)
    xr = LX1 - (uw + 5 if unit else 0)
    odo, ow = odometer(doc, anim, series, final, x=xr, y=y, size=NUM, anchor="end", top=top, bot=bot, lead=None)
    out = [mono(doc, LX0, y, label, fill=TEXT_2, face=MONO_B, em=0.14)]
    lw = width(label.upper(), MONO_B, LBL, track(LBL, 0.14))
    # the leader stops short of the widest the number gets, so a rolling value never sits on it
    x0, x1 = LX0 + lw + 9, xr - ow - 9
    if x1 - x0 > 8:
        out.append(f'<path d="M{f1(x0)} {f1(y - 1)}H{f1(x1)}" stroke="{TEXT_4}" stroke-dasharray="1 4" stroke-linecap="round"/>')
    out.append(odo)
    if unit:
        ux = LX1 - uw
        out.append(f'<g{" class=\"blk\"" if len(series) > 1 else ""}>')
        out.append(doc.text(ux, y, "day", face="sans-400", size=15, fill=TEXT_3))
        sx = ux + width("day", "sans-400", 15)
        fr, last = [], None
        for t, v in series:
            st = v != 1
            if st != last:
                fr.append((t, "opacity:1" if st else "opacity:0"))
                last = st
        cls = ""
        if len(fr) > 1:
            fr.append((T, fr[-1][1]))
            cls = f' class="{anim(fr, "step-end")}"'
        op = "" if final != 1 else ' opacity="0"'
        out.append(doc.text(sx, y, "s", face="sans-400", size=15, fill=TEXT_3, attrs=f"{cls.strip()}{op}".strip()))
        out.append("</g>")
    out.append(mono(doc, LX0, y + 20, caps[0], fill=CAPTION, em=fit_em(caps[0].upper(), MONO, LBL, 0.1, LX1 - LX0)))
    em = fit_em(caps[1].upper(), MONO, LBL, 0.1, LX1 - LX0)
    if cap_at is not None:
        out.append(f'<g class="{caption_fade(anim, cap_at)}">{mono(doc, LX0, y + 35, caps[1], fill=CAPTION, em=em)}</g>')
    else:
        out.append(mono(doc, LX0, y + 35, caps[1], fill=CAPTION, em=em))
    return "".join(out)


def handle(doc: Doc, text: str, x: float, y: float, max_w: float) -> str:
    """The @login in mono; tightens, shrinks, then truncates so it never leaves the column."""
    for size, ls in ((11.5, track(11.5, 0.04)), (11.5, 0.0), (11, 0.0), (10.5, 0.0)):
        if width(text, MONO, size, ls) <= max_w:
            return doc.text(x, y, text, face=MONO, size=size, fill=TEXT_3, ls=ls)
    while len(text) > 4 and width(text + "…", MONO, 10.5) > max_w:
        text = text[:-1]
    return doc.text(x, y, text + "…", face=MONO, size=10.5, fill=TEXT_3)


def span_text(a, b) -> str:
    if a == b:
        return md(a)
    if a.year != b.year:
        return f"{md(a)} ’{a.year % 100:02d} – {md(b)} ’{b.year % 100:02d}"
    return f"{md(a)} – {md(b)}"


def left_panel(doc: Doc, anim: Anim, s: dict, series, radar: Radar) -> str:
    out = [brand.mark(LX0 - 2, 40 - 17, 22)]
    out.append(doc.text(LX0 + 28, 40, "Contribution radar", face="sans-500", size=15.5, fill=TEXT_1, ls=-0.2))
    out.append(handle(doc, f"@{s['login']}", LX0, 64, LX1 - LX0))

    best = s["best_day"]
    if radar.boss:
        # the payout flash fills the whole HI-SCORE block, between its hairlines
        tl = radar.tl
        k = anim([(0, "opacity:0"), (tl, "opacity:0"), (tl + 0.08, "opacity:1"), (tl + 1.4, "opacity:0"),
                  (T, "opacity:0")], "ease-out")
        y0, y1 = RULES[0] + 6, RULES[1] - 6
        out.append(
            f'<rect class="{k}" x="{n(LX0 - 12)}" y="{n(y0)}" width="{n(LX1 - LX0 + 24)}" height="{n(y1 - y0)}" rx="8" '
            f'fill="{EMBER}" fill-opacity=".08" stroke="{EMBER}" stroke-opacity=".45" opacity="0"/>'
        )
    hi_caps = ["Best day", mdy(best["date"]) if best["count"] > 0 else "None yet"]
    if s["longest"] and s["longest_span"]:
        combo_caps = ["Longest streak", span_text(*s["longest_span"])]
        combo_at = radar.acq[radar.col_of[s["longest_span"][1]]] + 0.1
    else:
        combo_caps, combo_at = ["Longest streak", "None yet"], None
    if s["current"] and s["current_start"]:
        st = s["current_start"]
        since = f"Since {md(st)}" + (f" {st.year}" if st.year != s["today"].year else "")
        cur_caps, cur_at = ["Current streak", since], radar.acq[-1] + 0.1
    else:
        cur_caps, cur_at = ["Current streak", "None active"], None
    hi_at = radar.tl + 0.1 if radar.boss else None
    animated = bool(radar.active)

    for yy in RULES:
        out.append(f'<path d="M{n(LX0)} {n(yy)}H{n(LX1)}" stroke="{LINE_1}"/>')
    out.append(hud_row(doc, anim, ROWS[0], "Hi-score", series["hi"], best["count"], hi_caps,
                       cap_at=hi_at if animated else None, ember=best["count"] > 0))
    out.append(hud_row(doc, anim, ROWS[1], "Combo", series["combo"], s["longest"], combo_caps,
                       cap_at=combo_at if animated else None, unit=True))
    out.append(hud_row(doc, anim, ROWS[2], "Streak", series["streak"], s["current"], cur_caps,
                       cap_at=cur_at if animated else None, unit=True))

    first, last = s["weeks"][0][0]["date"], s["weeks"][-1][-1]["date"]
    out.append(mono(doc, LX0, 400, "Year span", fill=TEXT_2, face=MONO_B))
    span = f"{mdy(first)} – {mdy(last)}"
    out.append(mono(doc, LX0, 418, span, fill=CAPTION, em=fit_em(span, MONO, LBL, 0.1, LX1 - LX0)))
    y = 446
    out.append(
        f'<circle cx="{n(LX0 + 3)}" cy="{f1(y - CAP / 2)}" r="3" fill="{OK}">'
        '<animate attributeName="opacity" values="1;.25;1" dur="3s" repeatCount="indefinite"/></circle>'
    )
    out.append(doc.runs(LX0 + 13, y, [
        {"text": "UPDATED ", "face": MONO_B, "size": LBL, "fill": TEXT_2, "ls": track(LBL, 0.12)},
        {"text": f"{s['updated'].isoformat()} UTC", "face": MONO, "size": LBL, "fill": TEXT_3, "ls": track(LBL, 0.08)},
    ]))
    return "".join(out)


def status(doc: Doc, anim: Anim, s: dict, radar: Radar) -> str:
    """Top-right status line; one layer per phase. YEAR CLEARED is the static one."""
    y = 40
    if not radar.active:
        layers = [("Standby", "No signals yet", TEXT_3, None)]
    else:
        c = radar.clock
        if c.tb is not None:
            sweep = [(T_S, c.t_slow), (c.tb + c.hold, T_E)]
            lock = [(c.t_slow, c.tb + c.hold)]
        else:
            sweep, lock = [(T_S, T_E)], []
        layers = [
            ("Year cleared", f"{s['total']:,} signals", OK, [(-1, R0), (T_E, T + 1)]),
            ("Arming", "Calibrating rings", TEXT_3, [(R0, T_S)]),
            ("Sweep active", f"Scanning {len(s['weeks'])} weeks", SIGNAL, sweep),
        ]
        if lock:
            layers.append(("Target lock", f"Best day · {md(s['best_day']['date'])}", EMBER, lock))
    out = []
    hs = 11.0
    for head, sub, col, wins in layers:
        hw = width(head.upper(), MONO_B, hs, track(hs, 0.14))
        g = (
            f'<circle cx="{f1(RX1 - hw - 10)}" cy="{f1(y - fonts.metrics(MONO_B, hs)[2] / 2)}" r="3.2" fill="{col}"/>'
            + mono(doc, RX1, y, head, fill=col, face=MONO_B, size=hs, anchor="end")
            + mono(doc, RX1, y + 20, sub, fill=CAPTION, anchor="end", em=0.1)
        )
        if wins is None:
            out.append(f"<g>{g}</g>")
            continue
        on0 = any(a <= 0 for a, _ in wins)
        fr = [(0, "opacity:1" if on0 else "opacity:0")]
        for a, b in wins:
            if a > 0:
                fr += [(a + 0.1, "opacity:0"), (a + 0.26, "opacity:1")]
            if b < T:
                fr += [(b, "opacity:1"), (b + 0.1, "opacity:0")]
        fr.append((T, "opacity:1" if any(b >= T for _, b in wins) else "opacity:0"))
        fr.sort(key=lambda f: f[0])
        out.append(f'<g class="{anim(fr)}"{"" if on0 else " opacity=\"0\""}>{g}</g>')
    return "".join(out)


def log_panel(doc: Doc, anim: Anim, s: dict, radar: Radar) -> str:
    y = 110
    out = [mono(doc, RX0, y, "Contact log", fill=TEXT_2, face=MONO_B)]
    rows = radar.top
    out.append(mono(doc, RX1, y, (f"Top {len(rows)} days" if len(rows) > 1 else "Top day") if rows else "Top days", fill=CAPTION, anchor="end", em=0.1))
    y0, pitch = 135, 25
    if not rows:
        out.append(mono(doc, RX0, y0, "No contacts yet", fill=TEXT_3, em=0.1))
        for i in range(6):
            out.append(f'<path d="M{n(RX0)} {n(y0 + 8 + i * pitch)}H{n(RX1)}" stroke="{LINE_1}" stroke-dasharray="1 4"/>')
        return "".join(out)
    boss_date = radar.boss[1]["date"] if radar.boss else None
    for i, (c, day) in enumerate(rows):
        yy = y0 + i * pitch
        out.append(f'<path d="M{n(RX0)} {n(yy + 8)}H{n(RX1)}" stroke="{LINE_1}" stroke-dasharray="1 4"/>')
        is_boss = day["date"] == boss_date
        t = radar.acq[c] + (0.12 if is_boss else 0.05)
        r = R0 + 0.03 * (len(rows) - 1 - i)
        k = anim([(0, "opacity:1;transform:none"), (r, "opacity:1;transform:none"), (r + 0.16, "opacity:0;transform:none"),
                  (r + 0.17, "opacity:0;transform:translateX(-8px)"), (t, "opacity:0;transform:translateX(-8px)"),
                  (t + 0.22, "opacity:1;transform:none"), (T, "opacity:1;transform:none")], "cubic-bezier(.2,.7,.3,1)")
        cnt = f"{day['count']:,}"
        if is_boss:
            mark = (
                f'<path d="M{n(RX0)} {f1(yy - 4)}V{f1(yy - 7)}H{n(RX0 + 3)}M{n(RX0 + 5)} {f1(yy - 7)}H{n(RX0 + 8)}V{f1(yy - 4)}'
                f'M{n(RX0 + 8)} {f1(yy - 2)}V{f1(yy + 1)}H{n(RX0 + 5)}M{n(RX0 + 3)} {f1(yy + 1)}H{n(RX0)}V{f1(yy - 2)}" '
                f'stroke="{EMBER}" stroke-width="1.2"/>'
            )
            parts = [
                {"text": "BOSS ", "face": MONO_B, "size": LBL, "fill": EMBER, "ls": track(LBL, 0.12)},
                {"text": cnt, "face": MONO_B, "size": LBL, "fill": EMBER_HI, "ls": track(LBL, 0.06)},
                {"text": f" · {md(day['date'])}", "face": MONO, "size": LBL, "fill": EMBER, "ls": track(LBL, 0.1)},
            ]
        else:
            mark = f'<rect x="{n(RX0 + 1.5)}" y="{f1(yy - 6.5)}" width="5" height="5" rx="1" fill="{LEVELS[day["level"]]}"/>'
            parts = [
                {"text": "ACQUIRED ", "face": MONO, "size": LBL, "fill": TEXT_3, "ls": track(LBL, 0.12)},
                {"text": cnt, "face": MONO_B, "size": LBL, "fill": TEXT_1, "ls": track(LBL, 0.06)},
                {"text": f" · {md(day['date'])}", "face": MONO, "size": LBL, "fill": TEXT_3, "ls": track(LBL, 0.1)},
            ]
        out.append(f'<g class="{k}">{mark}{doc.runs(RX0 + 16, yy, parts)}</g>')
    return "".join(out)


def key_panel(doc: Doc, radar: Radar) -> str:
    """Level ramp, the dial's symbols, and how to read the dial."""
    out = [mono(doc, RX0, 302, "Key", fill=TEXT_2, face=MONO_B)]
    more_w = width("MORE", MONO, LBL, track(LBL, 0.14))
    x = RX1 - more_w
    out.append(mono(doc, x, 302, "More"))
    sw, gap = 11, 4
    xs = [x - 10 - sw - i * (sw + gap) for i in range(5)][::-1]
    for xx, col in zip(xs, LEVELS):
        out.append(f'<rect x="{f1(xx)}" y="{f1(302 - CAP / 2 - sw / 2)}" width="{sw}" height="{sw}" rx="2" fill="{col}"/>')
    out.append(mono(doc, xs[0] - 10, 302, "Less", anchor="end"))

    # the dial's symbols, as they appear on it
    def icon(kind: str, ix: float, cy: float) -> str:
        if kind == "cleared":
            return (f'<path d="M{f1(ix - 6.2)} {f1(cy + 3)}A8 8 0 0 1 {f1(ix + 6.2)} {f1(cy + 3)}" '
                    f'stroke="{OK}" stroke-width="1.8" stroke-linecap="round"/>')
        if kind == "today":
            return f'<circle cx="{f1(ix)}" cy="{f1(cy)}" r="4.6" stroke="{EMBER}" stroke-width="1.2"/>'
        k, a = 5, 3
        br = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, y0 = ix + sx * k, cy + sy * k
                br.append(f"M{f1(x0 - sx * a)} {f1(y0)}H{f1(x0)}V{f1(y0 - sy * a)}")
        return f'<path d="{"".join(br)}" stroke="{EMBER_HI}" stroke-width="1.2"/>'

    rows = [([("cleared", "Cleared rim")] if radar.active else []) + [("today", "Today")]]
    if radar.boss:
        rows.append([("boss", "Boss = best day")])
    for i, items in enumerate(rows):
        y = 326 + i * 22
        x = RX0
        for kind, label in items:
            out.append(icon(kind, x + 7, y - CAP / 2))
            out.append(mono(doc, x + 20, y, label, em=0.12))
            x += 20 + width(label.upper(), MONO, LBL, track(LBL, 0.12)) + 18

    out.append(mono(doc, RX0, 400, "Reading the dial", fill=TEXT_2, face=MONO_B))
    l1, l2 = "Spoke = week · ring = weekday", "Sun inside · sat outside"
    out.append(mono(doc, RX0, 418, l1, fill=CAPTION, em=fit_em(l1.upper(), MONO, LBL, 0.1, RX1 - RX0)))
    out.append(mono(doc, RX0, 433, l2, fill=CAPTION, em=fit_em(l2.upper(), MONO, LBL, 0.1, RX1 - RX0)))
    for yy in (RULES[0], RULES[2], RULES[3]):  # the log runs across the 182 rule's height
        out.append(f'<path d="M{n(RX0)} {n(yy)}H{n(RX1)}" stroke="{LINE_1}"/>')
    return "".join(out)


def ambient(doc: Doc) -> str:
    doc.defs(
        '<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">'
        f'<circle cx="9" cy="9" r=".95" fill="{TEXT_4}" fill-opacity=".5"/></pattern>'
        '<radialGradient id="dfade" cx=".5" cy=".5" r=".6">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".85"/>'
        '<stop offset=".6" stop-color="#fff" stop-opacity=".3"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="dmask"><rect width="{W}" height="{H}" fill="url(#dfade)"/></mask>'
        f'<radialGradient id="warm" cx=".5" cy=".5" r=".5">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".13"/>'
        f'<stop offset=".55" stop-color="#7a3d12" stop-opacity=".05"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
    )
    return (
        f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#dmask)"/>'
        f'<circle cx="{n(CX)}" cy="{n(CY)}" r="330" fill="url(#warm)"/>'
    )


# ---------------------------------------------------------------------------
def render(s: dict) -> dict[str, str]:
    best = s["best_day"]
    first, last = s["weeks"][0][0]["date"], s["weeks"][-1][-1]["date"]
    if s["total"]:
        desc = (
            f"An arcade radar of @{s['login']}'s contribution year, {mdy(first)} to {mdy(last)}: one spoke per week, "
            f"one ring per weekday, each day lit by its level. A sweep arm acquires every active day and rolls the "
            f"score up to {s['total']:,} contributions. Hi-score (best day) {best['count']:,} on {mdy(best['date'])}, "
            f"fought as the boss; combo (longest streak) {s['longest']:,} days; current streak {s['current']:,} days. "
            f"Ends on YEAR CLEARED · {s['total']:,} SIGNALS."
        )
    else:
        desc = (
            f"An arcade radar of @{s['login']}'s contribution year, {mdy(first)} to {mdy(last)}, "
            "with no contributions yet: the board is calm and reads NO SIGNALS YET."
        )
    doc = Doc(W, H, f"Contribution arcade for @{s['login']}", desc)
    anim = Anim(doc)
    radar = Radar(doc, anim, s)
    series = radar.series()
    if radar.active:
        doc.css(
            keyframes("blk", [(0, "opacity:1"), (R0, "opacity:1"), (R0 + 0.12, "opacity:0"), (SNAP + 0.04, "opacity:0"),
                              (R0 + 0.36, "opacity:1"), (T, "opacity:1")]),
            f".blk{{animation:blk {DUR} linear infinite}}",
        )
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{FH}" rx="{RADIUS}"/></clipPath>')
    doc.add(
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{FH}" rx="{RADIUS}" fill="{BG_0}"/>',
        f'<g clip-path="url(#frame)">{ambient(doc)}</g>',
        radar.render(series),
        left_panel(doc, anim, s, series, radar),
        status(doc, anim, s, radar),
        log_panel(doc, anim, s, radar),
        key_panel(doc, radar),
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{FH - 1}" rx="{RADIUS - .5}" stroke="{LINE_1}"/>',
    )
    return {"arcade.svg": doc.render()}
