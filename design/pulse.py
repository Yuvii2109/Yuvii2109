#!/usr/bin/env python3
"""GitHub pulse: a live contribution field + stats, drawn in the portfolio's language.

  GITHUB_TOKEN=... python design/pulse.py --login Yuvii2109 --out dist/pulse.svg
  GITHUB_TOKEN=... python design/pulse.py --login Yuvii2109 --save-json design/.cache/pulse.json --out x.svg
  python design/pulse.py --from-json design/.cache/pulse.json --out design/.preview/pulse.svg

One GraphQL snapshot (contribution calendar, followers, owned public non-fork
repositories with their stars and language bytes) becomes a 900-wide SVG made
with design/kit.py: the last year as the site's dot field lit in ember, a pulse
trace of the weekly totals that doubles as the stat strip's top rule, the stat
strip, the top languages as a thin stacked bar, and an "UPDATED" stamp.

HTTP is stdlib urllib only. The token is read from $GITHUB_TOKEN and is never
printed. Any API failure exits non-zero with a readable message.
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import brand  # noqa: E402
import fonts  # noqa: E402
from kit import (  # noqa: E402
    BG_0, BRAND, EMBER, EMBER_HI, FULL_W, GUTTER, LINE_1, OK, SIGNAL, SIM, TEXT_1, TEXT_2,
    TEXT_3, TEXT_4, Doc, n, track, width,
)

API = "https://api.github.com/graphql"
SCHEMA = 2  # 2: adds pinned repos + monthly activity (schema-1 snapshots still render)

# ---------------------------------------------------------------------------
# Data: fetch
# ---------------------------------------------------------------------------
Q_USER = """
query($login: String!) {
  user(login: $login) {
    login
    name
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""

Q_REPOS = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, ownerAffiliations: OWNER, isFork: false,
                 privacy: PUBLIC, orderBy: {field: NAME, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        stargazerCount
        languages(first: 50, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""

Q_PINS = """
query($login: String!) {
  user(login: $login) {
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name nameWithOwner url description isPrivate isFork isArchived
          stargazerCount forkCount pushedAt
          owner { login }
          primaryLanguage { name color }
        }
      }
    }
  }
}
"""

# One window per calendar month. The contributions API only reports public
# repositories here (private repo names never leak into the profile).
Q_MONTH = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      commitContributionsByRepository(maxRepositories: 10) {
        repository { nameWithOwner url isPrivate }
        contributions { totalCount }
      }
      repositoryContributions(first: 10) {
        nodes { occurredAt repository { nameWithOwner url isPrivate primaryLanguage { name } } }
      }
    }
  }
}
"""


class PulseError(RuntimeError):
    pass


def _graphql(token: str, query: str, variables: dict, *, attempts: int = 3) -> dict:
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        API,
        data=body,
        method="POST",
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "profile-pulse",
        },
    )
    last = "unknown error"
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                payload = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace").strip().replace("\n", " ")[:300]
            last = f"HTTP {e.code} {e.reason}: {detail}" if detail else f"HTTP {e.code} {e.reason}"
            if e.code in (401, 403, 404, 422):  # not worth retrying
                break
        except urllib.error.URLError as e:
            last = f"network error: {e.reason}"
        except (TimeoutError, json.JSONDecodeError) as e:
            last = f"{type(e).__name__}: {e}"
        else:
            if payload.get("errors"):
                msgs = "; ".join(str(err.get("message", err)) for err in payload["errors"])
                raise PulseError(f"GraphQL error: {msgs}")
            if "data" not in payload:
                raise PulseError("GraphQL response had no data")
            return payload["data"]
        if i + 1 < attempts:
            time.sleep(2 * (i + 1))
    raise PulseError(f"GitHub GraphQL request failed: {last}")


def fetch(login: str, token: str) -> dict:
    data = _graphql(token, Q_USER, {"login": login})
    user = data.get("user")
    if not user:
        raise PulseError(f"GitHub user {login!r} not found")
    nodes: list[dict] = []
    cursor, total = None, 0
    while True:
        page = _graphql(token, Q_REPOS, {"login": login, "cursor": cursor})["user"]["repositories"]
        total = page["totalCount"]
        nodes.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    user["repositories"] = {"totalCount": total, "nodes": nodes}

    pins = _graphql(token, Q_PINS, {"login": login})["user"]["pinnedItems"]["nodes"]

    # The last three calendar months (UTC), newest first.
    now = datetime.now(timezone.utc)
    months = []
    y, m = now.year, now.month
    for _ in range(3):
        start = datetime(y, m, 1, tzinfo=timezone.utc)
        end = datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=timezone.utc)
        to = min(end, now)
        c = _graphql(token, Q_MONTH, {
            "login": login,
            "from": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "to": to.strftime("%Y-%m-%dT%H:%M:%SZ"),
        })["user"]["contributionsCollection"]
        months.append({"month": f"{y:04d}-{m:02d}", **c})
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return {
        "schema": SCHEMA,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "login": user["login"],
        "user": user,
        "pins": pins,
        "months": months,
    }


# ---------------------------------------------------------------------------
# Data: derive
# ---------------------------------------------------------------------------
def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


# Notebook "bytes" are mostly stored cell outputs (plots, tables, base64 images),
# so they swamp the byte-weighted ranking without saying much about the code.
DEFAULT_EXCLUDED_LANGS = ("Jupyter Notebook",)


def stats(snap: dict, exclude_langs: tuple[str, ...] = DEFAULT_EXCLUDED_LANGS) -> dict:
    user = snap["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [
        sorted(
            ({"date": _d(day["date"]), "weekday": int(day["weekday"]), "count": int(day["contributionCount"])}
             for day in wk["contributionDays"]),
            key=lambda d: d["date"],
        )
        for wk in cal["weeks"]
    ]
    weeks = [wk for wk in weeks if wk]
    days = [d for wk in weeks for d in wk]
    if not days:
        raise PulseError("contribution calendar is empty")

    # Intensity levels: quartiles of the non-zero days. Tied counts share their
    # mid-rank (so a run of 1s doesn't jump a level), and the busiest count is
    # always level 4.
    nz = sorted(d["count"] for d in days if d["count"] > 0)
    for d in days:
        c = d["count"]
        if c <= 0:
            d["level"] = 0
        elif c == nz[-1]:
            d["level"] = 4
        else:
            mid = (bisect.bisect_left(nz, c) + bisect.bisect_right(nz, c)) / 2 / len(nz)
            d["level"] = max(1, min(4, math.ceil(4 * mid)))

    # Current streak: today may still be 0 without breaking it.
    i = len(days) - 1
    if days[i]["count"] == 0:
        i -= 1
    cur, cur_start = 0, None
    while i >= 0 and days[i]["count"] > 0:
        cur += 1
        cur_start = days[i]["date"]
        i -= 1

    best, best_span, run, run_start = 0, None, 0, None
    for d in days:
        if d["count"] > 0:
            if run == 0:
                run_start = d["date"]
            run += 1
            if run >= best:  # >= keeps the most recent of equal streaks
                best, best_span = run, (run_start, d["date"])
        else:
            run = 0

    repos = user["repositories"]
    langs: dict[str, int] = defaultdict(int)
    stars = 0
    for r in repos["nodes"]:
        stars += int(r.get("stargazerCount") or 0)
        for e in (r.get("languages") or {}).get("edges") or []:
            if e["node"]["name"] not in exclude_langs:
                langs[e["node"]["name"]] += int(e["size"])
    total_bytes = sum(langs.values())
    ranked = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    top = [(name, size / total_bytes * 100) for name, size in ranked[:5]] if total_bytes else []

    fetched = datetime.strptime(snap["fetched_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return {
        "login": snap.get("login") or user["login"],
        "weeks": weeks,
        "today": days[-1]["date"],
        "total": int(cal["totalContributions"]),
        "current": cur,
        "current_start": cur_start,
        "longest": best,
        "longest_span": best_span,
        "repos": int(repos["totalCount"]),
        "stars": stars,
        "followers": int(user["followers"]["totalCount"]),
        "languages": top,
        "other_pct": (100 - sum(p for _, p in top)) if top else 0.0,
        "updated": fetched.date(),
        "best_day": max(days, key=lambda d: (d["count"], d["date"])),
        "pins": _pins(snap),
        "activity": _activity(snap),
    }


def _pins(snap: dict) -> list[dict]:
    """Pinned repositories, public only, in profile order."""
    out = []
    for r in snap.get("pins") or []:
        if not r or r.get("isPrivate"):
            continue
        lang = r.get("primaryLanguage") or {}
        out.append({
            "name": r["name"],
            "full_name": r["nameWithOwner"],
            "owner": (r.get("owner") or {}).get("login", ""),
            "url": r["url"],
            "description": (r.get("description") or "").strip(),
            "language": lang.get("name"),
            "language_color": lang.get("color"),
            "stars": int(r.get("stargazerCount") or 0),
            "forks": int(r.get("forkCount") or 0),
            "pushed": _d(r["pushedAt"]) if r.get("pushedAt") else None,
            "fork": bool(r.get("isFork")),
            "archived": bool(r.get("isArchived")),
        })
    return out


def _activity(snap: dict) -> list[dict]:
    """Per-month public activity, newest month first."""
    out = []
    for m in snap.get("months") or []:
        repos = [
            {"name": c["repository"]["nameWithOwner"], "url": c["repository"]["url"],
             "commits": int(c["contributions"]["totalCount"])}
            for c in m.get("commitContributionsByRepository") or []
            if not c["repository"].get("isPrivate")
        ]
        created = [
            {"name": n["repository"]["nameWithOwner"], "url": n["repository"]["url"],
             "date": _d(n["occurredAt"]),
             "language": (n["repository"].get("primaryLanguage") or {}).get("name")}
            for n in (m.get("repositoryContributions") or {}).get("nodes") or []
            if not n["repository"].get("isPrivate")
        ]
        out.append({
            "month": m["month"],  # "YYYY-MM"
            "commits": sum(r["commits"] for r in repos),
            "repos": sorted(repos, key=lambda r: (-r["commits"], r["name"])),
            "pull_requests": int(m.get("totalPullRequestContributions") or 0),
            "issues": int(m.get("totalIssueContributions") or 0),
            "created": created,
            # Counted (never named) only if the user shares private contribution counts.
            "private": int(m.get("restrictedContributionsCount") or 0),
        })
    return out


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------
W = FULL_W
FX = FY = GUTTER
FW = W - 2 * GUTTER

LEVELS = ["#17191e", "#4a2a12", "#8a4a1c", "#c9752e", "#fda856"]
LANG_COLORS = [EMBER, SIGNAL, OK, SIM, BRAND]
OTHER_COLOR = "#3a3d44"

GRID_W = 811.2  # centre-to-centre span of the calendar columns
DOT_R = 5.0
MAX_HALOS = 18  # only the brightest days get an ember halo
MONO = "mono-400"
LBL = 10.5  # mono label size (the brief's floor at 900 wide)
CAP = fonts.metrics(MONO, LBL)[2]  # cap height, for centring dots on label text

# vertical rhythm (baselines / centres), all in viewBox units
Y_HEAD = 38
Y_MONTH = 70
Y_ROW0 = 86
TRACE_A = 18  # crest height of the busiest week on the pulse trace
Y_STRIP = 213  # the strip's top hairline, which is also the trace's baseline
Y_LABEL = Y_STRIP + 25
Y_NUM = Y_LABEL + 36  # 34px display numerals: ~11 clear under the label
Y_CAP = Y_NUM + 19
Y_LANG = Y_CAP + 30  # bar centre
Y_LEG = Y_LANG + 22  # legend baseline
Y_FOOT_RULE = Y_LEG + 20
Y_FOOT = Y_FOOT_RULE + 22
H = Y_FOOT + 18 + GUTTER

# Intro timeline (SMIL, begin="0s"). Every animated attribute's static value
# is the finished frame, so renderers without SMIL show the lit field.
T_SWEEP0 = 0.3  # the scan head enters the field
T_SWEEP = 1.7  # ... and needs this long to cross it
T_STATS = 0.7  # stat cells settle from here, staggered
T_BAR = 1.0  # language bar grows from here
T_END = 2.6  # one shared duration for all intro animations
T_LOOP = T_SWEEP0 + T_SWEEP + 0.2  # ambient loops (CSS) start after the sweep


def _mon(d: date) -> str:
    return d.strftime("%b").upper()


def _md(d: date) -> str:
    return f"{_mon(d)} {d.day}"


def _fmt(v: int) -> str:
    return f"{v:,}"


def _pct(p: float) -> str:
    if p >= 9.95:
        return f"{p:.0f}%"
    if p >= 0.1:
        return f"{p:.1f}%"
    return "<0.1%"


def _fit(text: str, face: str, size: float, em: float, max_w: float, min_size: float = LBL) -> tuple[float, float]:
    """Shrink tracking, then size, until `text` fits `max_w`. Returns (size, ls px)."""
    for e in (em, em * 0.75, em * 0.5, 0.04, 0.0):
        if width(text, face, size, track(size, e)) <= max_w:
            return size, track(size, e)
    s = size
    while s > min_size and width(text, face, s) > max_w:
        s -= 0.25
    return s, 0.0


def _mono(doc: Doc, x, y, text, *, fill=TEXT_3, size=LBL, em=0.14, anchor="start", max_w=None, face=MONO):
    text = text.upper()
    ls = track(size, em)
    if max_w is not None:
        size, ls = _fit(text, face, size, em, max_w)
    return doc.text(x, y, text, face=face, size=size, fill=fill, ls=ls, anchor=anchor)


def _hold(attr: str, before: str, after: str, t0: float, t1: float, *, ease: bool = True) -> str:
    """SMIL intro that holds `before` until t0, eases to `after` by t1, then freezes.
    Starts at 0s on a shared T_END timeline; the element's static value must be `after`."""
    kt = f"0;{n(t0 / T_END)};{n(t1 / T_END)};1"
    spl = ' calcMode="spline" keySplines="0 0 1 1;.16 1 .3 1;0 0 1 1"' if ease else ""
    return (
        f'<animate attributeName="{attr}" values="{before};{before};{after};{after}" keyTimes="{kt}" '
        f'dur="{T_END}s" begin="0s" fill="freeze"{spl}/>'
    )


def _hold_move(before: str, t0: float, t1: float) -> str:
    kt = f"0;{n(t0 / T_END)};{n(t1 / T_END)};1"
    return (
        f'<animateTransform attributeName="transform" type="translate" values="{before};{before};0 0;0 0" '
        f'keyTimes="{kt}" dur="{T_END}s" begin="0s" fill="freeze" calcMode="spline" '
        f'keySplines="0 0 1 1;.16 1 .3 1;0 0 1 1"/>'
    )


FULL_ORBS = [
    (318, 53, 3.2, 14, 3, 19, -4), (604, 51, 2.6, -12, 4, 23, -11), (882, 262, 3.6, -4, 12, 21, -7),
    (468, 24, 2.4, 12, 3, 25, -15), (884, 120, 3, -4, 14, 17, -2),
]


def _backdrop(doc: Doc, x0: float, y0: float, p: float, h: float = H, orbs_at=FULL_ORBS) -> str:
    """The site's dot field, on the calendar's own pitch, with warm light."""
    doc.defs(
        f'<pattern id="field" x="{n(x0 - p / 2)}" y="{n(y0 - p / 2)}" width="{n(p)}" height="{n(p)}" '
        f'patternUnits="userSpaceOnUse"><circle cx="{n(p / 2)}" cy="{n(p / 2)}" r=".95" fill="{TEXT_4}" '
        f'fill-opacity=".6"/></pattern>'
        '<radialGradient id="fieldfade" cx=".5" cy=".28" r=".72">'
        '<stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        '<stop offset=".5" stop-color="#fff" stop-opacity=".35"/>'
        '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="fieldmask"><rect width="{W}" height="{n(h)}" fill="url(#fieldfade)"/></mask>'
        f'<radialGradient id="warm" cx=".92" cy=".26" r=".6">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".14"/>'
        f'<stop offset=".5" stop-color="#7a3d12" stop-opacity=".05"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="warm2" cx=".18" cy="1.1" r=".6">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".08"/>'
        f'<stop offset="1" stop-color="{BG_0}" stop-opacity="0"/></radialGradient>'
    )
    doc.defs(
        f'<radialGradient id="spark"><stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".35" stop-color="{EMBER}" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="2"/></filter>'
    )
    doc.css(
        "@keyframes drift{0%,100%{transform:translate(0,0)}50%{transform:translate(var(--dx),var(--dy))}}",
        "@keyframes flick{0%,100%{opacity:.35}50%{opacity:1}}",
        ".orb{animation:drift var(--d) ease-in-out infinite,flick calc(var(--d) / 3) ease-in-out infinite;"
        "animation-delay:var(--o)}",
    )
    orbs = []
    # (x, y, r, dx, dy, period, phase): the band under the header and the two
    # side margins; none of them crosses the calendar, the trace or any text
    for x, y, r, dx, dy, d, o in orbs_at:
        orbs.append(
            f'<g class="orb" style="--d:{d}s;--o:{o}s;--dx:{dx}px;--dy:{dy}px">'
            f'<circle cx="{x}" cy="{y}" r="{n(r * 2.6)}" fill="url(#spark)" opacity=".5" filter="url(#soft)"/>'
            f'<circle cx="{x}" cy="{y}" r="{n(r * .45)}" fill="{EMBER_HI}" opacity=".65"/></g>'
        )
    return (
        f'<rect width="{W}" height="{n(h)}" fill="url(#warm)"/>'
        f'<rect width="{W}" height="{n(h)}" fill="url(#warm2)"/>'
        f'<rect width="{W}" height="{n(h)}" fill="url(#field)" mask="url(#fieldmask)"/>'
        + "".join(orbs)
    )


def _header(doc: Doc, s: dict, L: float, R: float) -> str:
    y = Y_HEAD
    out = [brand.mark(L - 2, y - 17, 22)]
    title = "GitHub pulse"
    out.append(doc.text(L + 28, y, title, face="sans-500", size=15.5, fill=TEXT_1, ls=-0.2))
    hx = L + 28 + width(title, "sans-500", 15.5, -0.2) + 12
    # the handle keeps GitHub's casing (mono, lightly tracked, like the hero's URL)
    out.append(doc.text(hx, y, f"@{s['login']}", face=MONO, size=11.5, fill=TEXT_3, ls=track(11.5, 0.04)))

    # legend: LESS ● ● ● ● ● MORE, right aligned, right above the field
    more_w = width("MORE", MONO, LBL, track(LBL, 0.14))
    less_w = width("LESS", MONO, LBL, track(LBL, 0.14))
    step = 15.6
    x = R - more_w
    out.append(_mono(doc, x, y, "MORE"))
    cy = y - CAP / 2
    xs = [x - 12 - DOT_R - i * step for i in range(5)][::-1]
    for cx, col in zip(xs, LEVELS):
        out.append(f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{n(DOT_R)}" fill="{col}"/>')
    out.append(_mono(doc, xs[0] - DOT_R - 12 - less_w, y, "LESS"))
    return "".join(out)


def _trace_d(pts: list[tuple[float, float]]) -> str:
    """Smooth path through `pts` with a flat tangent at every point, so a crest
    never overshoots its week and a quiet week never dips below the baseline."""
    (x, y), rest = pts[0], pts[1:]
    d = [f"M{n(x)} {n(y)}"]
    for nx, ny in rest:
        h = (nx - x) / 2
        d.append(f"C{n(x + h)} {n(y)} {n(nx - h)} {n(ny)} {n(nx)} {n(ny)}")
        x, y = nx, ny
    return "".join(d)


def _calendar(doc: Doc, s: dict) -> tuple[str, float, float, float, float]:
    weeks = s["weeks"]
    ncols = len(weeks)
    p = GRID_W / max(1, ncols - 1)
    x0 = W / 2 - GRID_W / 2
    L, R = x0 - DOT_R, x0 + GRID_W + DOT_R

    def cx(c: int) -> float:
        return x0 + c * p

    def cy(r: int) -> float:
        return Y_ROW0 + r * p

    out = []

    # month labels at the column holding the 1st; at least 3 columns apart
    marks: list[tuple[int, str]] = []
    for c, wk in enumerate(weeks):
        for d in wk:
            if d["date"].day == 1:
                marks.append((c, _mon(d["date"])))
    if not marks or marks[0][0] >= 3:
        marks.insert(0, (0, _mon(weeks[0][0]["date"])))
    labels: list[tuple[int, str]] = []
    for c, m in marks:
        if labels and c - labels[-1][0] < 3:
            labels.pop()  # the earlier, partial month gives way
        labels.append((c, m))
    for c, m in labels:
        lx = min(cx(c) - DOT_R, R - width(m, MONO, LBL, track(LBL, 0.12)))  # a month starting today stays inside
        out.append(_mono(doc, lx, Y_MONTH, m, em=0.12))

    last = ncols - 1
    hottest = sorted((d for wk in weeks for d in wk if d["level"] == 4), key=lambda d: (-d["count"], d["date"]))
    glowing = {d["date"] for d in hottest[:MAX_HALOS]}
    base, lit, halos = [], [], []
    for c, wk in enumerate(weeks):
        dots = []
        for d in wk:
            x, y = cx(c), cy(d["weekday"])
            base.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(DOT_R)}" fill="{LEVELS[0]}"/>')
            if d["level"]:
                dots.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(DOT_R)}" fill="{LEVELS[d["level"]]}"/>')
                if d["date"] in glowing:
                    halos.append(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(DOT_R * 2.8)}" fill="url(#hot)"/>')
        if c == last:
            lit.append(f'<g class="now">{"".join(dots)}</g>')
        else:
            lit.extend(dots)

    # One soft-edged wipe reveals the lit layers left to right. Its static
    # position is "everything revealed".
    edge = 70
    travel = (R - L) + 2 * edge
    t0, t1 = T_SWEEP0, T_SWEEP0 + T_SWEEP
    kt = f"0;{n(t0 / T_END)};{n(t1 / T_END)};1"
    doc.defs(
        f'<linearGradient id="wipe" gradientUnits="userSpaceOnUse" x1="{n(R + 8)}" y1="0" x2="{n(R + 8 + edge)}" y2="0">'
        '<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
        f'<animateTransform attributeName="gradientTransform" type="translate" '
        f'values="{n(-travel)} 0;{n(-travel)} 0;0 0;0 0" keyTimes="{kt}" dur="{T_END}s" begin="0s" fill="freeze"/>'
        "</linearGradient>"
        f'<mask id="reveal" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{n(H)}">'
        f'<rect width="{W}" height="{n(H)}" fill="url(#wipe)"/></mask>'
        f'<radialGradient id="hot"><stop offset="0" stop-color="{EMBER}" stop-opacity=".38"/>'
        f'<stop offset=".45" stop-color="{EMBER}" stop-opacity=".1"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="nowcol" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".04"/>'
        f'<stop offset=".5" stop-color="{EMBER}" stop-opacity=".2"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity=".04"/></linearGradient>'
        f'<linearGradient id="scan" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity="0"/>'
        f'<stop offset=".75" stop-color="{EMBER}" stop-opacity=".16"/>'
        f'<stop offset=".96" stop-color="{EMBER_HI}" stop-opacity=".7"/>'
        f'<stop offset="1" stop-color="{EMBER_HI}" stop-opacity="0"/></linearGradient>'
    )

    # the latest week: a soft ember column that breathes (CSS loop)
    top, bot = cy(0) - p / 2, cy(6) + p / 2
    colx = cx(last)
    glow = (
        f'<rect class="nowglow" x="{n(colx - p / 2 + .5)}" y="{n(top)}" width="{n(p - 1)}" '
        f'height="{n(bot - top)}" rx="{n((p - 1) / 2)}" fill="url(#nowcol)"/>'
    )
    out.append(f'<g mask="url(#reveal)">{glow}{"".join(halos)}</g>')
    out.append("".join(base))
    out.append(f'<g mask="url(#reveal)">{"".join(lit)}</g>')

    # The pulse trace: each week's total, read straight off the column above
    # it, lifts the strip's hairline into an ember crest. Flat weeks stay on
    # the hairline (the stroke fades to nothing at the baseline).
    yb = Y_STRIP
    sums = [sum(d["count"] for d in wk) for wk in weeks]
    vmax = max(sums) or 1
    pts = [(L, yb)] + [(cx(c), yb - TRACE_A * math.sqrt(v / vmax)) for c, v in enumerate(sums)]
    d = _trace_d(pts)
    xe, ye = pts[-1]
    doc.defs(
        f'<linearGradient id="tracefill" gradientUnits="userSpaceOnUse" x1="0" y1="{n(yb - TRACE_A)}" x2="0" y2="{n(yb)}">'
        f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="traceline" gradientUnits="userSpaceOnUse" x1="0" y1="{n(yb - TRACE_A)}" x2="0" y2="{n(yb)}">'
        f'<stop offset="0" stop-color="{EMBER_HI}"/>'
        f'<stop offset=".55" stop-color="{EMBER}" stop-opacity=".9"/>'
        f'<stop offset=".88" stop-color="{EMBER}" stop-opacity=".3"/>'
        f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></linearGradient>'
    )
    out.append(
        f'<g mask="url(#reveal)">'
        f'<path d="{d}L{n(xe)} {n(yb)}Z" fill="url(#tracefill)"/>'
        f'<path d="{d}" stroke="url(#traceline)" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="{n(xe)}" cy="{n(ye)}" r="2.4" fill="{EMBER_HI}"/>'
        "</g>"
    )
    # ...and once the sweep is done a signal runs along it every few seconds
    # (ambient; hidden in the static frame, like the scan head).
    per = 9
    out.append(
        f'<g opacity="0">'
        f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.05;.62;.68;1" dur="{per}s" '
        f'begin="{T_LOOP + 0.6:.1f}s" repeatCount="indefinite"/>'
        f'<animateMotion path="{d}" keyPoints="0;1;1" keyTimes="0;.68;1" calcMode="linear" dur="{per}s" '
        f'begin="{T_LOOP + 0.6:.1f}s" repeatCount="indefinite"/>'
        f'<circle r="7" fill="url(#spark)" opacity=".85"/><circle r="1.7" fill="{EMBER_HI}"/></g>'
    )

    # today: an ember ring (appears as the scan reaches it) and a ripple loop
    tday = weeks[-1][-1]
    tx, ty = cx(last), cy(tday["weekday"])
    arrive = t0 + T_SWEEP * ((tx - L + edge) / travel)
    out.append(
        f'<circle cx="{n(tx)}" cy="{n(ty)}" r="{n(DOT_R + 3.2)}" stroke="{EMBER}" stroke-width="1.3">'
        + _hold("opacity", "0", "1", arrive, arrive + 0.35)
        + "</circle>"
        f'<circle class="ripple" cx="{n(tx)}" cy="{n(ty)}" r="{n(DOT_R + 3.2)}" stroke="{EMBER_HI}" '
        f'stroke-width="1" opacity="0"/>'
    )

    # scan head riding the wipe edge once, then gone (static: hidden)
    sw = 46
    # its bright edge rides the reveal front (60% into the soft edge)
    sx = (R + 8 - travel + 0.6 * edge) - 0.96 * sw
    out.append(
        f'<rect x="{n(sx)}" y="{n(top - 6)}" width="{sw}" height="{n(yb + 2 - (top - 6))}" rx="3" '
        f'fill="url(#scan)" opacity="0">'
        f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
        f'keyTimes="0;{n(t0 / T_END)};{n((t0 + .12) / T_END)};{n((t1 - .25) / T_END)};{n(t1 / T_END)};1" '
        f'dur="{T_END}s" begin="0s" fill="freeze"/>'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="0 0;0 0;{n(travel)} 0;{n(travel)} 0" keyTimes="{kt}" dur="{T_END}s" begin="0s" fill="freeze"/>'
        "</rect>"
    )
    doc.css(
        "@keyframes beat{0%,100%{opacity:1}50%{opacity:.5}}",
        f".now{{animation:beat 3.2s ease-in-out {T_LOOP:.1f}s infinite}}",
        "@keyframes glow{0%,100%{opacity:1}50%{opacity:.2}}",
        f".nowglow{{animation:glow 3.2s ease-in-out {T_LOOP:.1f}s infinite}}",
        "@keyframes ripple{0%{opacity:.8;transform:scale(1)}70%,100%{opacity:0;transform:scale(2.2)}}",
        f".ripple{{transform-box:fill-box;transform-origin:center;"
        f"animation:ripple 3.2s ease-out {T_LOOP:.1f}s infinite}}",
    )
    return "".join(out), L, R, p, x0


def _silver(doc: Doc) -> None:
    doc.defs(
        '<linearGradient id="silver" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#e9ebef"/><stop offset=".55" stop-color="#c3c6cd"/>'
        '<stop offset="1" stop-color="#9da1aa"/></linearGradient>'
    )


NUM, NUM_LS = 34, -0.7  # stat numerals (display cut, silver)
CAPTION = "#7d8089"  # between TEXT_3 and TEXT_4: quieter than labels, still legible


def _strip(doc: Doc, s: dict, L: float, R: float) -> tuple[str, list[float]]:
    _silver(doc)
    cw = (R - L) / 6
    cols = [L + i * cw for i in range(6)]
    inner = cw - 20

    def days(v: int) -> str:
        return "day" if v == 1 else "days"

    if s["current"] and s["current_start"]:
        st = s["current_start"]
        cur_cap = f"Since {_md(st)}" + (f" ’{st.year % 100:02d}" if st.year != s["today"].year else "")
    else:
        cur_cap = "None active"
    if s["longest"] and s["longest_span"]:
        a, b = s["longest_span"]
        if a == b:
            long_cap = _md(a)
        elif a.year != b.year:
            long_cap = f"{_md(a)} ’{a.year % 100:02d} – {_md(b)}"
        else:
            long_cap = f"{_md(a)} – {_md(b)}"
    else:
        long_cap = "None yet"
    cells = [
        ("Contributions", _fmt(s["total"]), "", "Last 12 months"),
        ("Current streak", _fmt(s["current"]), days(s["current"]), cur_cap),
        ("Longest streak", _fmt(s["longest"]), days(s["longest"]), long_cap),
        ("Repos", _fmt(s["repos"]), "", "Public · no forks"),
        ("Stars", _fmt(s["stars"]), "", "On those repos"),
        ("Followers", _fmt(s["followers"]), "", "On GitHub"),
    ]
    out = [f'<path d="M{n(L)} {Y_STRIP}H{n(R)}" stroke="{LINE_1}"/>']
    for i, (label, num, unit, cap) in enumerate(cells):
        x = cols[i]
        if i:
            out.append(f'<path d="M{n(x - 10)} {Y_STRIP + 14}V{Y_CAP + 5}" stroke="{LINE_1}"/>')
        g = [_mono(doc, x, Y_LABEL, label, max_w=inner)]
        size = NUM
        unit_w = width(" " + unit, "sans-400", 15) if unit else 0
        while size > 20 and width(num, "display-650", size, NUM_LS) + unit_w > inner:
            size -= 1
        g.append(doc.text(x, Y_NUM, num, face="display-650", size=size, fill="url(#silver)", ls=NUM_LS))
        if unit:
            ux = x + width(num, "display-650", size, NUM_LS) + 5
            g.append(doc.text(ux, Y_NUM, unit, face="sans-400", size=15, fill=TEXT_3))
        g.append(_mono(doc, x, Y_CAP, cap, fill=CAPTION, em=0.1, max_w=inner))
        t0 = T_STATS + i * 0.08
        out.append(
            f'<g>{_hold("opacity", "0", "1", t0, t0 + .6)}{_hold_move("0 6", t0, t0 + .6)}{"".join(g)}</g>'
        )
    return "".join(out), cols


def _legend_layout(langs, start: float, room: float):
    """Flow the legend entries; tighten gaps, then tracking, then truncate names."""
    for gap, em in ((26, 0.1), (20, 0.1), (16, 0.08), (14, 0.05), (12, 0.02)):
        items = []
        for name, p in langs:
            nm, pct = name.upper(), _pct(p)
            nw = width(nm, MONO, LBL, track(LBL, em))
            pw = width(pct, MONO, LBL, track(LBL, 0.06))
            items.append([nm, pct, nw, pw])
        total = sum(14 + it[2] + 7 + it[3] for it in items) + gap * (len(items) - 1)
        if total <= room:
            return items, gap, em
    # still too wide: truncate the longest names until it fits
    while total > room:
        it = max(items, key=lambda it: it[2])
        if len(it[0]) <= 4:
            break
        it[0] = it[0][:-2].rstrip() + "…"
        old = it[2]
        it[2] = width(it[0], MONO, LBL, track(LBL, em))
        total -= old - it[2]
    return items, gap, em


def _languages(doc: Doc, s: dict, cols: list[float], R: float) -> str:
    L = cols[0]
    out = [_mono(doc, L, Y_LANG + CAP / 2, "Top languages")]
    out.append(_mono(doc, L, Y_LEG, "By bytes", fill=CAPTION, em=0.1))
    bx, bw, bh = cols[1], R - cols[1], 6
    by = Y_LANG - bh / 2
    out.append(f'<rect x="{n(bx)}" y="{n(by)}" width="{n(bw)}" height="{bh}" rx="3" fill="{LINE_1}" opacity=".7"/>')
    langs = s["languages"]
    if not langs:
        out.append(_mono(doc, bx, Y_LEG, "No public language data yet", fill=TEXT_3, em=0.1))
        return "".join(out)

    segs = [(p, LANG_COLORS[i]) for i, (_, p) in enumerate(langs)]
    if s["other_pct"] > 0.05:
        segs.append((s["other_pct"], OTHER_COLOR))
    gap = 2
    x = bx
    rects = []
    for i, (p, col) in enumerate(segs):
        w = bw * p / 100
        last = i == len(segs) - 1
        sw = max(1.5, (bx + bw - x) if last else w - gap)
        rects.append(f'<rect x="{n(x)}" y="{n(by)}" width="{n(sw)}" height="{bh}" fill="{col}"/>')
        x += w
    # the bar grows in once (SMIL on the clip width; static = full)
    doc.defs(
        f'<clipPath id="barclip"><rect x="{n(bx)}" y="{n(by)}" width="{n(bw)}" height="{bh}" rx="3">'
        + _hold("width", "0", n(bw), T_BAR, T_BAR + 1.2)
        + "</rect></clipPath>"
    )
    out.append(f'<g clip-path="url(#barclip)">{"".join(rects)}</g>')

    items, igap, em = _legend_layout(langs, bx, R - bx)
    x = bx
    for i, (nm, pct, nw, pw) in enumerate(items):
        out.append(f'<circle cx="{n(x + 4)}" cy="{n(Y_LEG - CAP / 2)}" r="4" fill="{LANG_COLORS[i]}"/>')
        out.append(doc.text(x + 14, Y_LEG, nm, face=MONO, size=LBL, fill=TEXT_2, ls=track(LBL, em)))
        out.append(doc.text(x + 14 + nw + 7, Y_LEG, pct, face=MONO, size=LBL, fill=TEXT_3, ls=track(LBL, 0.06)))
        x += 14 + nw + 7 + pw + igap
    return "".join(out)


def _footer(doc: Doc, s: dict, L: float, R: float, y_rule: float = Y_FOOT_RULE, y: float = Y_FOOT) -> str:
    out = [f'<path d="M{n(L)} {n(y_rule)}H{n(R)}" stroke="{LINE_1}"/>']
    out.append(
        f'<circle cx="{n(L + 3)}" cy="{n(y - CAP / 2)}" r="3" fill="{OK}">'
        '<animate attributeName="opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></circle>'
    )
    out.append(
        doc.runs(L + 14, y, [
            {"text": "UPDATED ", "face": "mono-700", "size": LBL, "fill": TEXT_1, "ls": track(LBL, 0.14)},
            {"text": f"{s['updated'].isoformat()} UTC · GITHUB GRAPHQL", "face": MONO, "size": LBL,
             "fill": TEXT_3, "ls": track(LBL, 0.1)},
        ])
    )
    out.append(_mono(doc, R, y, "Refreshed daily by GitHub Actions", anchor="end", em=0.1, fill=TEXT_3))
    return "".join(out)


def _days(v: int) -> str:
    return f"{v:,} day" if v == 1 else f"{v:,} days"


def render(s: dict) -> str:
    langs = ", ".join(f"{name} {_pct(p)}" for name, p in s["languages"]) or "none yet"
    title = f"GitHub pulse for @{s['login']}"
    desc = (
        f"{s['total']:,} contributions in the last 12 months, drawn as a field of dots that light up "
        f"week by week, over a pulse line of the weekly totals. Current streak {_days(s['current'])}, longest streak {_days(s['longest'])}. "
        f"{s['repos']} public repositories (not forks) with {s['stars']} stars, {s['followers']} followers. "
        f"Top languages by bytes: {langs}. Updated {s['updated'].isoformat()} UTC from the GitHub GraphQL API."
    )
    doc = Doc(W, H, title, desc)
    cal, L, R, p, x0 = _calendar(doc, s)
    strip, cols = _strip(doc, s, L, R)
    ph = H - 2 * GUTTER
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{n(ph)}" rx="20"/></clipPath>')
    doc.add(
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{n(ph)}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">',
        _backdrop(doc, x0, Y_ROW0, p),
        "</g>",
        _header(doc, s, L, R),
        cal,
        strip,
        _languages(doc, s, cols, R),
        _footer(doc, s, L, R),
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{n(ph - 1)}" rx="19.5" stroke="{LINE_1}"/>',
    )
    return doc.render()


# ---------------------------------------------------------------------------
# Compact card: the stats the contribution radar does not already show
# (repos, stars, followers, top languages), with no calendar of its own.
# ---------------------------------------------------------------------------
C_STRIP = 62  # top hairline under the header
C_LABEL = C_STRIP + 27
C_NUM = C_LABEL + 36
C_CAP = C_NUM + 19
C_LEG_LH = 18  # legend line height when it wraps
C_T0 = 0.2  # stat cells settle from here (shared T_END timeline)
COMPACT_ORBS = [(318, 50, 3.0, 14, 3, 19, -4), (604, 48, 2.6, -12, 4, 23, -11), (884, 150, 3.2, -4, 10, 21, -7)]


def _compact_languages(doc: Doc, s: dict, x0: float, R: float) -> tuple[str, float]:
    """Label row, a bar level with the numerals, and a legend that wraps. Returns (svg, last baseline)."""
    out = [_mono(doc, x0, C_LABEL, "Top languages")]
    out.append(_mono(doc, R, C_LABEL, "By bytes", fill=CAPTION, em=0.1, anchor="end"))
    bw, bh = R - x0, 8
    by = C_NUM - 12 - bh / 2
    out.append(f'<rect x="{n(x0)}" y="{n(by)}" width="{n(bw)}" height="{bh}" rx="4" fill="{LINE_1}" opacity=".7"/>')
    langs = s["languages"]
    if not langs:
        out.append(_mono(doc, x0, C_CAP, "No public language data yet", fill=TEXT_3, em=0.1))
        return "".join(out), C_CAP
    segs = [(p, LANG_COLORS[i]) for i, (_, p) in enumerate(langs)]
    if s["other_pct"] > 0.05:
        segs.append((s["other_pct"], OTHER_COLOR))
    x, rects = x0, []
    for i, (p, col) in enumerate(segs):
        w = bw * p / 100
        last = i == len(segs) - 1
        sw = max(1.5, (x0 + bw - x) if last else w - 2)
        rects.append(f'<rect x="{n(x)}" y="{n(by)}" width="{n(sw)}" height="{bh}" fill="{col}"/>')
        x += w
    doc.defs(
        f'<clipPath id="barclip"><rect x="{n(x0)}" y="{n(by)}" width="{n(bw)}" height="{bh}" rx="4">'
        + _hold("width", "0", n(bw), C_T0 + .3, C_T0 + 1.5)
        + "</rect></clipPath>"
    )
    out.append(f'<g clip-path="url(#barclip)">{"".join(rects)}</g>')
    em, gap = 0.1, 20
    x, y = x0, C_CAP
    for i, (name, p) in enumerate(langs):
        nm, pct = name.upper(), _pct(p)
        nw = width(nm, MONO, LBL, track(LBL, em))
        pw = width(pct, MONO, LBL, track(LBL, 0.06))
        if nw + pw + 21 > bw:  # one entry wider than the whole block: shorten its name
            while len(nm) > 4 and nw + pw + 21 > bw:
                nm = nm[:-2].rstrip() + "…"
                nw = width(nm, MONO, LBL, track(LBL, em))
        w = 14 + nw + 7 + pw
        if x > x0 and x + w > R:
            x, y = x0, y + C_LEG_LH
        out.append(f'<circle cx="{n(x + 4)}" cy="{n(y - CAP / 2)}" r="4" fill="{LANG_COLORS[i]}"/>')
        out.append(doc.text(x + 14, y, nm, face=MONO, size=LBL, fill=TEXT_2, ls=track(LBL, em)))
        out.append(doc.text(x + 14 + nw + 7, y, pct, face=MONO, size=LBL, fill=TEXT_3, ls=track(LBL, 0.06)))
        x += w + gap
    return "".join(out), y


def render_compact(s: dict) -> str:
    """Header, Repos / Stars / Followers, and the top-languages bar beside them."""
    L = W / 2 - GRID_W / 2 - DOT_R
    R = W / 2 + GRID_W / 2 + DOT_R
    cw = (R - L) / 6
    cols = [L + i * cw for i in range(6)]
    inner = cw - 20

    # measure the languages block first: it sets the card height
    probe = Doc(W, 10, "", "")
    _, last = _compact_languages(probe, s, cols[3], R)
    y_rule = max(C_CAP, last) + 22
    y_foot = y_rule + 22
    h = y_foot + 18 + GUTTER

    langs = ", ".join(f"{name} {_pct(p)}" for name, p in s["languages"]) or "none yet"
    desc = (
        f"GitHub stats for @{s['login']}: {s['repos']} public repositories (not forks) with {s['stars']} stars, "
        f"{s['followers']} followers. Top languages by bytes: {langs}. "
        f"Updated {s['updated'].isoformat()} UTC from the GitHub GraphQL API."
    )
    doc = Doc(W, h, f"GitHub stats for @{s['login']}", desc)
    _silver(doc)

    head = [brand.mark(L - 2, Y_HEAD - 17, 22)]
    title = "GitHub pulse"
    head.append(doc.text(L + 28, Y_HEAD, title, face="sans-500", size=15.5, fill=TEXT_1, ls=-0.2))
    hx = L + 28 + width(title, "sans-500", 15.5, -0.2) + 12
    head.append(doc.text(hx, Y_HEAD, f"@{s['login']}", face=MONO, size=11.5, fill=TEXT_3, ls=track(11.5, 0.04)))
    head.append(_mono(doc, R, Y_HEAD, "Profile stats", anchor="end"))

    cells = [
        ("Repos", _fmt(s["repos"]), "Public · no forks"),
        ("Stars", _fmt(s["stars"]), "On those repos"),
        ("Followers", _fmt(s["followers"]), "On GitHub"),
    ]
    strip = [f'<path d="M{n(L)} {C_STRIP}H{n(R)}" stroke="{LINE_1}"/>']
    for i, (label, num, cap) in enumerate(cells):
        x = cols[i]
        if i:
            strip.append(f'<path d="M{n(x - 10)} {C_STRIP + 14}V{C_CAP + 5}" stroke="{LINE_1}"/>')
        size = NUM
        while size > 20 and width(num, "display-650", size, NUM_LS) > inner:
            size -= 1
        g = [
            _mono(doc, x, C_LABEL, label, max_w=inner),
            doc.text(x, C_NUM, num, face="display-650", size=size, fill="url(#silver)", ls=NUM_LS),
            _mono(doc, x, C_CAP, cap, fill=CAPTION, em=0.1, max_w=inner),
        ]
        t0 = C_T0 + i * 0.08
        strip.append(f'<g>{_hold("opacity", "0", "1", t0, t0 + .6)}{_hold_move("0 6", t0, t0 + .6)}{"".join(g)}</g>')
    strip.append(f'<path d="M{n(cols[3] - 10)} {C_STRIP + 14}V{C_CAP + 5}" stroke="{LINE_1}"/>')
    lang_svg, _ = _compact_languages(doc, s, cols[3], R)

    p = GRID_W / 52
    ph = h - 2 * GUTTER
    doc.defs(f'<clipPath id="frame"><rect x="{FX}" y="{FY}" width="{FW}" height="{n(ph)}" rx="20"/></clipPath>')
    doc.add(
        f'<rect x="{FX}" y="{FY}" width="{FW}" height="{n(ph)}" rx="20" fill="{BG_0}"/>',
        '<g clip-path="url(#frame)">',
        _backdrop(doc, L + DOT_R, C_STRIP, p, h, COMPACT_ORBS),
        "</g>",
        "".join(head),
        "".join(strip),
        lang_svg,
        _footer(doc, s, L, R, y_rule, y_foot),
        f'<rect x="{FX + .5}" y="{FY + .5}" width="{FW - 1}" height="{n(ph - 1)}" rx="19.5" stroke="{LINE_1}"/>',
    )
    return doc.render()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Render the GitHub pulse SVG.")
    ap.add_argument("--login", help="GitHub login to read (required unless --from-json)")
    ap.add_argument("--out", type=Path, required=True, help="SVG file to write")
    ap.add_argument("--save-json", type=Path, metavar="PATH", help="also save the raw snapshot here")
    ap.add_argument("--from-json", type=Path, metavar="PATH", help="render offline from a saved snapshot")
    ap.add_argument(
        "--exclude-lang", action="append", metavar="NAME",
        help="leave a language out of the top-languages bar (repeatable; "
        f"default: {', '.join(DEFAULT_EXCLUDED_LANGS)}; pass --exclude-lang none to keep everything)",
    )
    ap.add_argument("--compact", action="store_true",
                    help="stats + languages only, no calendar (the README pairs it with the contribution radar)")
    a = ap.parse_args(argv)

    try:
        if a.from_json:
            snap = json.loads(a.from_json.read_text(encoding="utf-8"))
        else:
            if not a.login:
                ap.error("--login is required unless --from-json is given")
            token = os.environ.get("GITHUB_TOKEN", "").strip()
            if not token:
                raise PulseError("GITHUB_TOKEN is not set")
            snap = fetch(a.login, token)
        if a.save_json:
            a.save_json.parent.mkdir(parents=True, exist_ok=True)
            a.save_json.write_text(json.dumps(snap, indent=1) + "\n", encoding="utf-8")
        excluded = tuple(a.exclude_lang) if a.exclude_lang else DEFAULT_EXCLUDED_LANGS
        if excluded == ("none",):
            excluded = ()
        s = stats(snap, excluded)
        svg = render_compact(s) if a.compact else render(s)
    except PulseError as e:
        print(f"pulse: error: {e}", file=sys.stderr)
        return 1
    except (OSError, KeyError, TypeError, ValueError) as e:
        print(f"pulse: error: could not read the snapshot ({type(e).__name__}: {e})", file=sys.stderr)
        return 1

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(svg, encoding="utf-8")
    print(
        f"pulse -> {a.out}  {len(svg.encode()) / 1024:.1f} KB  "
        f"({s['total']:,} contributions, streak {s['current']}/{s['longest']}, "
        f"{s['repos']} repos, {s['stars']} stars, {s['followers']} followers)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
