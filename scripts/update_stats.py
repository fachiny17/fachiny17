#!/usr/bin/env python3
"""Generate the live GitHub stat cards for the profile README.

Runs inside GitHub Actions (stdlib only, no pip install).  It

  1. pulls your lifetime activity with the GraphQL API,
  2. analyses it (streaks, weekly rhythm, language mix, yearly growth ...),
  3. renders dark + light SVG cards into ./assets,
  4. rewrites the "featured projects" block in README.md.

Usage
    GH_TOKEN=... GH_USER=fachiny17 python scripts/update_stats.py
    python scripts/update_stats.py --sample --out preview     # offline preview
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import re
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from theme import (MONO, PALETTES, SANS, card_shell, esc, fmt, icon, smooth_path, trunc, wrap)  # noqa: E402

API = "https://api.github.com/graphql"
FULL, HALF = 830, 405

# Languages you never want counted (e.g. generated / vendored noise).
# Jupyter notebooks store outputs as JSON so they can dominate the byte count;
# add "Jupyter Notebook" here if you prefer to see only hand-written code.
EXCLUDE_LANGS: set[str] = set()

# Repos never shown in "featured projects" (the profile repo is always skipped).
EXCLUDE_REPOS: set[str] = set()

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
WEEKDAYS_LONG = ["Sundays", "Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays"]


# ------------------------------------------------------------------ fetch ----
def gql(query: str, variables: dict, token: str) -> dict:
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        API,
        data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                out = json.load(r)
            if "errors" in out and not out.get("data"):
                raise RuntimeError(out["errors"])
            return out["data"]
        except Exception as e:  # noqa: BLE001 - retry on anything transient
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"GitHub API failed: {last}")


Q_PROFILE = """
query($login:String!){
  user(login:$login){
    login name createdAt
    followers{totalCount}
    pullRequests{totalCount}
    merged:pullRequests(states:MERGED){totalCount}
    issues{totalCount}
    recentPRs:pullRequests(first:5, orderBy:{field:CREATED_AT,direction:DESC}){
      nodes{ title state createdAt repository{nameWithOwner} }
    }
    contributedTo:repositoriesContributedTo(first:1, contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}
    repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false, first:100, orderBy:{field:PUSHED_AT,direction:DESC}){
      totalCount
      nodes{
        name description url stargazerCount forkCount pushedAt isArchived
        primaryLanguage{name color}
        languages(first:10, orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}
      }
    }
  }
}"""

Q_YEAR = """
query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){
    contributionsCollection(from:$from,to:$to){
      totalCommitContributions totalIssueContributions
      totalPullRequestContributions totalPullRequestReviewContributions
      contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount weekday } } }
    }
  }
}"""


def fetch(login: str, token: str) -> dict:
    u = gql(Q_PROFILE, {"login": login}, token)["user"]
    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)

    years, days = [], {}
    for y in range(created.year, now.year + 1):
        frm = max(created, dt.datetime(y, 1, 1, tzinfo=dt.timezone.utc))
        to = min(now, dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        c = gql(Q_YEAR, {"login": login, "from": frm.isoformat(), "to": to.isoformat()}, token)["user"][
            "contributionsCollection"
        ]
        cal = c["contributionCalendar"]
        years.append(
            dict(
                year=y,
                total=cal["totalContributions"],
                commits=c["totalCommitContributions"],
                prs=c["totalPullRequestContributions"],
                issues=c["totalIssueContributions"],
                reviews=c["totalPullRequestReviewContributions"],
            )
        )
        for wk in cal["weeks"]:
            for d in wk["contributionDays"]:
                days[d["date"]] = (d["contributionCount"], d["weekday"])

    repos = u["repositories"]["nodes"]
    return dict(
        login=u["login"],
        name=u["name"],
        since=created.year,
        followers=u["followers"]["totalCount"],
        prs=u["pullRequests"]["totalCount"],
        prs_merged=u["merged"]["totalCount"],
        issues=u["issues"]["totalCount"],
        contributed_to=u["contributedTo"]["totalCount"],
        repo_count=u["repositories"]["totalCount"],
        commits=sum(y["commits"] for y in years),
        reviews=sum(y["reviews"] for y in years),
        stars=sum(r["stargazerCount"] for r in repos),
        years=years,
        days=days,
        repos=repos,
        recent_prs=[dict(title=n["title"], state=n["state"], created=n["createdAt"], repo=n["repository"]["nameWithOwner"])
                    for n in u["recentPRs"]["nodes"]],
    )


def sample() -> dict:
    """Deterministic fake data so the layout can be previewed offline."""
    rnd = random.Random(17)
    today = dt.date.today()
    start = dt.date(today.year - 4, 3, 1)
    days, d = {}, start
    wd_w = [0.35, 1.0, 1.15, 1.25, 1.1, 0.9, 0.45]
    while d <= today:
        age = (d - start).days / ((today - start).days or 1)
        wd = (d.weekday() + 1) % 7
        base = 0.4 + 5.2 * age * age
        n = 0 if rnd.random() > min(0.88, 0.25 + 0.7 * age) else int(rnd.expovariate(1 / (base * wd_w[wd] + 0.3)))
        days[d.isoformat()] = (n, wd)
        d += dt.timedelta(days=1)
    years = []
    for y in range(start.year, today.year + 1):
        tot = sum(v[0] for k, v in days.items() if k.startswith(str(y)))
        years.append(dict(year=y, total=tot, commits=int(tot * .9), prs=int(tot * .03), issues=int(tot * .01), reviews=0))
    langs = [("Python", "#3572A5", 62), ("Jupyter Notebook", "#DA5B0B", 21), ("HTML", "#e34c26", 9), ("JavaScript", "#f1e05a", 5), ("CSS", "#663399", 3)]
    repos = [
        dict(name=f"sample-repo-{i}", description="Placeholder description for layout preview of a featured project card.",
             url="https://github.com/example/sample", stargazerCount=[5, 2, 1, 1, 0, 0][i], forkCount=i % 2, pushedAt="2026-11-2%dT10:00:00Z" % i,
             isArchived=False, primaryLanguage=dict(name=langs[i % 5][0], color=langs[i % 5][1]),
             languages=dict(edges=[dict(size=s * 100, node=dict(name=n, color=c)) for n, c, s in langs]))
        for i in range(6)
    ]
    return dict(login="fachiny17", name="IHEANYI, FAVOUR CHISOM", since=2022, followers=0, prs=11, prs_merged=9,
                issues=3, contributed_to=14, repo_count=17, commits=2100, reviews=0, stars=9,
                years=years, days=days, repos=repos,
                recent_prs=[dict(title="Add data validation to the training pipeline", state="MERGED", created="2026-12-02T10:00:00Z", repo="example/ml-project"),
                            dict(title="Fix unit conversion in stress calculator", state="OPEN", created="2026-11-20T10:00:00Z", repo="example/eng-tools"),
                            dict(title="Update README with setup steps", state="CLOSED", created="2026-11-03T10:00:00Z", repo="example/docs")]
                if os.environ.get("PREVIEW_PRS") else [])


# ---------------------------------------------------------------- analyse ----
def analyse(data: dict) -> dict:
    today = dt.date.today()
    all_days = {dt.date.fromisoformat(k): v[0] for k, v in data["days"].items()}
    wd_of = {dt.date.fromisoformat(k): v[1] for k, v in data["days"].items()}

    # contiguous series from first recorded day to today
    first = min(all_days)
    series, d = [], first
    while d <= today:
        series.append((d, all_days.get(d, 0)))
        d += dt.timedelta(days=1)

    # streaks
    longest = (0, None, None)
    run, run_start = 0, None
    for d, n in series:
        if n > 0:
            if run == 0:
                run_start = d
            run += 1
            if run > longest[0]:
                longest = (run, run_start, d)
        else:
            run = 0
    cur, i = 0, len(series) - 1
    if series[i][1] == 0:  # today not done yet - don't break the streak
        i -= 1
    cur_end = series[i][0] if i >= 0 else today
    while i >= 0 and series[i][1] > 0:
        cur += 1
        i -= 1

    # last 12 months
    cutoff = today - dt.timedelta(days=364)
    last = [(d, n) for d, n in series if d >= cutoff]
    total_12 = sum(n for _, n in last)
    active = sum(1 for _, n in last if n)
    best = max(last, key=lambda x: x[1]) if last else (today, 0)

    # weekly buckets (53 points)
    weeks = defaultdict(int)
    for d, n in last:
        weeks[(d - cutoff).days // 7] += n
    last_k = max(weeks)
    if (last[-1][0] - (cutoff + dt.timedelta(days=7 * last_k))).days < 3:  # trailing partial week
        last_k -= 1
    raw = [weeks[k] for k in range(last_k + 1)]
    sm = [(raw[max(i - 1, 0)] + 2 * raw[i] + raw[min(i + 1, len(raw) - 1)]) / 4 for i in range(len(raw))]
    weekly = [(cutoff + dt.timedelta(days=7 * k), sm[k]) for k in range(len(raw))]

    # weekday rhythm
    by_wd = [0] * 7
    for d, n in last:
        by_wd[(d.weekday() + 1) % 7] += n

    # languages (bytes across owned, non-fork repos)
    bytes_by = defaultdict(int)
    color_of = {}
    for r in data["repos"]:
        for e in r["languages"]["edges"]:
            nm = e["node"]["name"]
            if nm in EXCLUDE_LANGS:
                continue
            bytes_by[nm] += e["size"]
            color_of[nm] = e["node"]["color"] or "#8b98ab"
    tot_b = sum(bytes_by.values()) or 1
    langs = sorted(((n, color_of[n], b / tot_b * 100) for n, b in bytes_by.items()), key=lambda x: -x[2])

    # featured repos
    pool = [r for r in data["repos"] if not r["isArchived"] and r["name"].lower() != data["login"].lower()
            and r["name"] not in EXCLUDE_REPOS]
    pool.sort(key=lambda r: (r["stargazerCount"], r["pushedAt"]), reverse=True)

    return dict(
        longest=longest, current=cur, current_end=cur_end, total_12=total_12, active=active,
        best=best, last=last, weekly=weekly, by_wd=by_wd, langs=langs, featured=pool[:6],
        avg_week=total_12 / 52.0, today=today,
    )


# ----------------------------------------------------------------- render ----
def short_date(d: dt.date, year: bool = False) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}" + (f", {d.year}" if year else "")


def footer(w: int, h: int, t: dict, today: dt.date) -> str:
    return (f'<text x="{w - 26}" y="{h - 14}" text-anchor="end" font-family="{MONO}" font-size="9.5" '
            f'fill="{t["faint"]}" opacity=".8">updated {today.isoformat()}</text>')


def tile(x, y, w, h, t, ic, color, value, label, delay):
    return (
        f'<g class="rise" style="animation-delay:{delay:.2f}s">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{t["card2"]}"/>'
        f'<rect x="{x + 12}" y="{y + 14}" width="34" height="34" rx="9" fill="{color}" opacity=".14"/>'
        f'{icon(ic, x + 12 + 8, y + 14 + 8, 18, color)}'
        f'<text x="{x + 58}" y="{y + 34}" font-size="22" font-weight="700" fill="{t["text"]}">{esc(value)}</text>'
        f'<text x="{x + 58}" y="{y + 51}" font-size="11" fill="{t["muted"]}">{esc(label)}</text>'
        f"</g>"
    )


def card_overview(d, a, t):
    w, h = FULL, 230
    out = [card_shell(w, h, t, "GitHub in numbers", "GitHub in numbers", f"@{d['login']} · since {d['since']}")]
    tiles = [
        ("commit", t["c1"], fmt(d["commits"]), "Commits"),
        ("pr", t["c2"], fmt(d["prs"]), f"PRs · {d['prs_merged']} merged"),
        ("issue", t["c4"], fmt(d["issues"]), "Issues opened"),
        ("review", t["c5"], fmt(d["reviews"]), "Code reviews"),
        ("star", t["c3"], fmt(d["stars"]), "Stars earned"),
        ("repo", t["c1"], fmt(d["repo_count"]), "Public repositories"),
        ("contrib", t["c2"], fmt(d["contributed_to"]), "Contributed to"),
        ("users", t["c4"], fmt(d["followers"]), "Followers"),
    ]
    tw, th, gap, x0, y0 = 184, 66, 12, 26, 54
    for i, (ic, col, val, lab) in enumerate(tiles):
        r, c = divmod(i, 4)
        out.append(tile(x0 + c * (tw + gap), y0 + r * (th + 10), tw, th, t, ic, col, val, lab, 0.05 * i))
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def stat_row(x, y, t, ic, color, value, label, sub=""):
    return (
        f'<rect x="{x}" y="{y}" width="34" height="34" rx="9" fill="{color}" opacity=".14"/>'
        f'{icon(ic, x + 8, y + 8, 18, color)}'
        f'<text x="{x + 46}" y="{y + 15}" font-size="17" font-weight="700" fill="{t["text"]}">{esc(value)}</text>'
        f'<text x="{x + 46}" y="{y + 31}" font-size="11" fill="{t["muted"]}">{esc(label)}'
        f'<tspan fill="{t["faint"]}">{esc(sub)}</tspan></text>'
    )


def card_activity(d, a, t):
    w, h = FULL, 262
    uid = t["name"]
    defs = (
        f'<linearGradient id="ar{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["c1"]}" stop-opacity=".38"/>'
        f'<stop offset="1" stop-color="{t["c1"]}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="ln{uid}" x1="0" x2="1"><stop offset="0" stop-color="{t["c2"]}"/><stop offset="1" stop-color="{t["c1"]}"/></linearGradient>'
    )
    out = [card_shell(w, h, t, "Contribution activity", "Contribution activity", "last 12 months", defs)]

    out.append(f'<text x="26" y="78" font-size="30" font-weight="700" fill="{t["text"]}">{fmt(a["total_12"])}'
               f'<tspan font-size="13" font-weight="500" fill="{t["muted"]}"> contributions · {a["active"]} active days · {a["avg_week"]:.1f}/week</tspan></text>')

    # chart
    cx0, cx1, base, top = 52, 556, 214, 100
    wk = a["weekly"]
    mx = max((v for _, v in wk), default=1) or 1
    nice = max(4, int(math.ceil(mx / 4.0) * 4))  # round axis max to a multiple of 4
    step = (cx1 - cx0) / max(1, len(wk) - 1)
    pts = [(cx0 + i * step, base - (v / nice) * (base - top)) for i, (_, v) in enumerate(wk)]
    for frac in (0, .5, 1):
        gy = base - frac * (base - top)
        out.append(f'<line x1="{cx0}" x2="{cx1}" y1="{gy:.1f}" y2="{gy:.1f}" stroke="{t["grid"]}" '
                   f'{"" if frac == 0 else "stroke-dasharray=\"3 5\""}/>')
        out.append(f'<text x="{cx0 - 10}" y="{gy + 3.5:.1f}" text-anchor="end" font-family="{MONO}" font-size="9.5" fill="{t["faint"]}">{int(nice * frac)}</text>')
    line = smooth_path(pts, 0.4)
    out.append(f'<path d="{line} L{pts[-1][0]:.1f},{base} L{pts[0][0]:.1f},{base} Z" fill="url(#ar{uid})" class="rise"/>')
    out.append(f'<path d="{line}" pathLength="1" fill="none" stroke="url(#ln{uid})" stroke-width="2.4" stroke-linecap="round" '
               f'stroke-dasharray="1" style="animation:sweep 1.6s ease-out both"/>')
    ex, ey = pts[-1]
    out.append(f'<circle class="ping" cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{t["c1"]}"/>'
               f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="4" fill="{t["c1"]}" stroke="{t["card"]}" stroke-width="2"/>')
    # month labels
    last_x, last_m = -99, None
    for i, (d0, _) in enumerate(wk):
        if d0.month != last_m:
            last_m = d0.month
            x = pts[i][0]
            if x - last_x >= 38 and x < cx1 - 14:
                out.append(f'<text x="{x:.1f}" y="{base + 20}" font-size="10.5" fill="{t["faint"]}">{MONTHS[d0.month - 1]}</text>')
                last_x = x

    # right panel
    out.append(f'<line x1="590" x2="590" y1="56" y2="{h - 30}" stroke="{t["border"]}"/>')
    lg, ls, le = a["longest"]
    rng = f" · {short_date(ls)}–{short_date(le)}" if ls else ""
    out.append(stat_row(616, 58, t, "flame", t["c3"], f'{a["current"]} days', "Current streak"))
    out.append(stat_row(616, 114, t, "bolt", t["c1"], f"{lg} days", "Longest", rng))
    bd, bn = a["best"][0], a["best"][1]
    out.append(stat_row(616, 170, t, "calendar", t["c2"], f"{bn} contributions", "Busiest day", f" · {short_date(bd)}"))
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_languages(d, a, t):
    w, h = HALF, 252
    langs = a["langs"]
    top = langs[:5]
    other = sum(p for _, _, p in langs[5:])
    rows = [(n, c, p) for n, c, p in top] + ([("Other", t["faint"], other)] if other >= 0.5 else [])
    out = [card_shell(w, h, t, "Top languages", "Top languages", "by code size")]
    bx, by, bw = 26, 54, w - 52
    out.append(f'<clipPath id="lc{t["name"]}"><rect x="{bx}" y="{by}" width="{bw}" height="10" rx="5"/></clipPath>')
    out.append(f'<g clip-path="url(#lc{t["name"]})"><rect x="{bx}" y="{by}" width="{bw}" height="10" fill="{t["card2"]}"/>')
    x = bx
    for n, c, p in rows:
        sw = bw * p / 100
        out.append(f'<rect class="grow" x="{x:.1f}" y="{by}" width="{max(sw, 0):.1f}" height="10" fill="{c}"/>')
        out.append(f'<rect x="{x + sw - 1:.1f}" y="{by}" width="2" height="10" fill="{t["card"]}"/>')
        x += sw
    out.append("</g>")
    for i, (n, c, p) in enumerate(rows):
        y = 98 + i * 26
        out.append(f'<g class="rise" style="animation-delay:{0.06 * i:.2f}s">'
                   f'<circle cx="32" cy="{y - 4}" r="5" fill="{c}"/>'
                   f'<text x="46" y="{y}" font-size="13" fill="{t["text"]}">{esc(n)}</text>'
                   f'<rect x="196" y="{y - 8}" width="130" height="5" rx="2.5" fill="{t["card2"]}"/>'
                   f'<rect class="grow" x="196" y="{y - 8}" width="{max(130 * p / 100, 2):.1f}" height="5" rx="2.5" fill="{c}"/>'
                   f'<text x="{w - 26}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{t["muted"]}">{p:.1f}%</text></g>')
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_mix(d, a, t):
    w, h = HALF, 252
    out = [card_shell(w, h, t, "Contribution mix", "Contribution mix", "all time")]
    parts = [("Commits", d["commits"], t["c1"]), ("Pull requests", d["prs"], t["c2"]),
             ("Issues", d["issues"], t["c4"]), ("Reviews", d["reviews"], t["c5"])]
    total = sum(v for _, v, _ in parts) or 1
    # keep tiny-but-real slices visible (legend still shows the true percentage)
    vis = [max(v / total, 0.03) if v else 0 for _, v, _ in parts]
    s = sum(vis) or 1
    vis = [v / s for v in vis]
    cx, cy, r, sw = 100, 146, 56, 17
    C = 2 * math.pi * r
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["card2"]}" stroke-width="{sw}"/>')
    acc = 0.0
    out.append(f'<g transform="rotate(-90 {cx} {cy})" class="rise">')
    for (n, v, c), f in zip(parts, vis):
        if f <= 0:
            continue
        dash = max(f * C - 3, 1)
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c}" stroke-width="{sw}" '
                   f'stroke-dasharray="{dash:.2f} {C - dash:.2f}" stroke-dashoffset="{-acc * C:.2f}" stroke-linecap="butt"/>')
        acc += f
    out.append("</g>")
    out.append(f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" font-size="22" font-weight="700" fill="{t["text"]}">{fmt(total)}</text>')
    out.append(f'<text x="{cx}" y="{cy + 22}" text-anchor="middle" font-size="10" fill="{t["muted"]}">total</text>')
    for i, (n, v, c) in enumerate(parts):
        y = 70 + i * 39
        pct = v / total * 100
        out.append(f'<g class="rise" style="animation-delay:{0.08 * i:.2f}s">'
                   f'<rect x="200" y="{y - 2}" width="10" height="10" rx="3" fill="{c}"/>'
                   f'<text x="218" y="{y + 8}" font-size="13" fill="{t["text"]}">{n}</text>'
                   f'<text x="218" y="{y + 25}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{fmt(v)}'
                   f'<tspan fill="{t["faint"]}"> · {pct:.1f}%</tspan></text></g>')
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_weekday(d, a, t):
    w, h = HALF, 252
    uid = t["name"]
    defs = (f'<linearGradient id="wb{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["c1"]}"/>'
            f'<stop offset="1" stop-color="{t["c2"]}"/></linearGradient>')
    out = [card_shell(w, h, t, "Weekly rhythm", "Weekly rhythm", "last 12 months", defs)]
    vals = a["by_wd"]
    mx = max(vals) or 1
    peak = vals.index(mx)
    out.append(f'<text x="26" y="64" font-size="13" fill="{t["muted"]}">Most active on '
               f'<tspan font-weight="700" fill="{t["c1"]}">{WEEKDAYS_LONG[peak]}</tspan></text>')
    base, top = 198, 98
    step = (w - 52) / 7
    for i, v in enumerate(vals):
        bh = max((v / mx) * (base - top), 3)
        x = 26 + i * step + (step - 30) / 2
        hot = i == peak
        out.append(
            f'<rect x="{x:.1f}" y="{base - (base - top):.1f}" width="30" height="{base - top}" rx="8" fill="{t["card2"]}"/>'
            f'<rect class="growY" style="animation-delay:{0.06 * i:.2f}s" x="{x:.1f}" y="{base - bh:.1f}" width="30" height="{bh:.1f}" rx="8" '
            f'fill="{"url(#wb" + uid + ")" if hot else t["c1"]}" opacity="{1 if hot else .45}"/>'
            f'<text x="{x + 15:.1f}" y="{base - bh - 7:.1f}" text-anchor="middle" font-family="{MONO}" font-size="9.5" '
            f'fill="{t["text"] if hot else t["faint"]}">{v}</text>'
            f'<text x="{x + 15:.1f}" y="{base + 20}" text-anchor="middle" font-size="11" fill="{t["text"] if hot else t["muted"]}" '
            f'font-weight="{600 if hot else 400}">{WEEKDAYS[i]}</text>'
        )
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_years(d, a, t):
    w, h = HALF, 252
    uid = t["name"]
    defs = (f'<linearGradient id="yb{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["c1"]}"/>'
            f'<stop offset="1" stop-color="{t["c2"]}"/></linearGradient>')
    out = [card_shell(w, h, t, "Year by year", "Year by year", "all time", defs)]
    ys = d["years"][-6:]
    mx = max((y["total"] for y in ys), default=1) or 1
    peak = max(ys, key=lambda y: y["total"])
    out.append(f'<text x="26" y="64" font-size="13" fill="{t["muted"]}">Peak year '
               f'<tspan font-weight="700" fill="{t["c1"]}">{peak["year"]}</tspan> · {fmt(peak["total"])} contributions</text>')
    base, top = 198, 100
    step = (w - 52) / len(ys)
    bw = min(44, step * 0.58)
    for i, y in enumerate(ys):
        bh = max(y["total"] / mx * (base - top), 3)
        x = 26 + i * step + (step - bw) / 2
        cur = i == len(ys) - 1
        out.append(
            f'<rect x="{x:.1f}" y="{top}" width="{bw:.1f}" height="{base - top}" rx="8" fill="{t["card2"]}"/>'
            f'<rect class="growY" style="animation-delay:{0.07 * i:.2f}s" x="{x:.1f}" y="{base - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="8" '
            f'fill="{"url(#yb" + uid + ")" if cur else t["c2"]}" opacity="{1 if cur else .5}"/>'
            f'<text x="{x + bw / 2:.1f}" y="{base - bh - 7:.1f}" text-anchor="middle" font-family="{MONO}" font-size="9.5" '
            f'fill="{t["text"] if cur else t["faint"]}">{fmt(y["total"])}</text>'
            f'<text x="{x + bw / 2:.1f}" y="{base + 20}" text-anchor="middle" font-size="11" '
            f'fill="{t["text"] if cur else t["muted"]}" font-weight="{600 if cur else 400}">{y["year"]}</text>'
        )
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_heatmap(d, a, t):
    w, h = FULL, 214
    out = [card_shell(w, h, t, "Contribution heatmap", "Contribution heatmap", f"{a['active']} active days · last 12 months")]
    last = a["last"]
    start = last[0][0]
    sow = start - dt.timedelta(days=(start.weekday() + 1) % 7)  # weeks start on Sunday
    mx = max(n for _, n in last) or 1
    x0, y0, cs, step = 58, 58, 11, 14
    ops = (0, .28, .5, .75, 1)
    cols = defaultdict(list)
    labels, last_lbl = [], -9
    for d0, n in last:
        col, row = (d0 - sow).days // 7, (d0.weekday() + 1) % 7
        lvl = 0 if n == 0 else min(4, max(1, math.ceil(4 * n / mx)))
        fill = t["card2"] if lvl == 0 else t["c1"]
        cols[col].append(f'<rect x="{x0 + col * step}" y="{y0 + row * step}" width="{cs}" height="{cs}" rx="3" '
                         f'fill="{fill}" opacity="{1 if lvl == 0 else ops[lvl]}"/>')
        if d0.day <= 7 and row == 0 and col - last_lbl >= 3:
            labels.append((col, MONTHS[d0.month - 1]))
            last_lbl = col
    for col in sorted(cols):
        out.append(f'<g class="rise" style="animation-delay:{col * 0.012:.3f}s">{"".join(cols[col])}</g>')
    for col, m in labels:
        out.append(f'<text x="{x0 + col * step}" y="{y0 - 8}" font-size="10" fill="{t["faint"]}">{m}</text>')
    for row, nm in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="26" y="{y0 + row * step + 9}" font-family="{MONO}" font-size="9.5" fill="{t["faint"]}">{nm}</text>')
    ly = y0 + 7 * step + 18
    out.append(f'<text x="{x0}" y="{ly + 9}" font-size="10.5" fill="{t["faint"]}">Less</text>')
    for i in range(5):
        out.append(f'<rect x="{x0 + 32 + i * 15}" y="{ly}" width="{cs}" height="{cs}" rx="3" '
                   f'fill="{t["card2"] if i == 0 else t["c1"]}" opacity="{1 if i == 0 else ops[i]}"/>')
    out.append(f'<text x="{x0 + 32 + 5 * 15 + 4}" y="{ly + 9}" font-size="10.5" fill="{t["faint"]}">More</text>')
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_prs(d, a, t):
    prs = d.get("recent_prs") or []
    rows = max(len(prs), 1)
    w, h = FULL, 58 + rows * 46 + 22
    out = [card_shell(w, h, t, "Recent pull requests", "Recent pull requests", f"{d['prs']} total · {d['prs_merged']} merged")]
    if not prs:
        out.append(f'<text x="26" y="92" font-size="13" fill="{t["muted"]}">No pull requests yet. Your next one will show up here.</text>')
    style = {"MERGED": ("MERGED", t["c2"]), "OPEN": ("OPEN", t["c4"]), "CLOSED": ("CLOSED", t["c5"])}
    for i, p in enumerate(prs):
        y = 58 + i * 46
        label, col = style.get(p["state"], (p["state"], t["muted"]))
        when = dt.datetime.fromisoformat(p["created"].replace("Z", "+00:00"))
        if i:
            out.append(f'<line x1="26" x2="{w - 26}" y1="{y - 6}" y2="{y - 6}" stroke="{t["grid"]}"/>')
        out.append(
            f'<g class="rise" style="animation-delay:{0.07 * i:.2f}s">'
            f'<rect x="26" y="{y + 4}" width="72" height="24" rx="12" fill="{col}" opacity=".15"/>'
            f'<text x="62" y="{y + 20}" text-anchor="middle" font-family="{MONO}" font-size="10.5" font-weight="700" '
            f'letter-spacing="1" fill="{col}">{label}</text>'
            f'<text x="114" y="{y + 15}" font-size="14" font-weight="600" fill="{t["text"]}">{esc(trunc(p["title"], 68))}</text>'
            f'<text x="114" y="{y + 32}" font-family="{MONO}" font-size="10.5" fill="{t["muted"]}">{esc(p["repo"])}</text>'
            f'<text x="{w - 26}" y="{y + 20}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{t["faint"]}">'
            f'{MONTHS[when.month - 1]} {when.day}, {when.year}</text></g>'
        )
    out.append(footer(w, h, t, a["today"]))
    out.append("</svg>")
    return "".join(out)


def card_repo(r, t, today):
    w, h = HALF, 128
    out = [card_shell(w, h, t, r["name"], "", "")]
    # card_shell draws an empty label + dot; replace the header with the repo name
    out[0] = out[0].replace(f'<circle cx="26" cy="28" r="3.5" fill="{t["c1"]}"/>', "")
    out.append(icon("repo", 24, 20, 17, t["c1"]))
    out.append(f'<text x="48" y="34" font-size="15" font-weight="700" fill="{t["c1"]}">{esc(trunc(r["name"], 32))}</text>')
    lines = wrap(r.get("description") or "No description yet.", 58, 2)
    for i, ln in enumerate(lines):
        out.append(f'<text x="26" y="{60 + i * 17}" font-size="12" fill="{t["muted"]}">{esc(ln)}</text>')
    y = h - 20
    x = 26
    lang = r.get("primaryLanguage")
    if lang:
        out.append(f'<circle cx="{x + 4}" cy="{y - 4}" r="4.5" fill="{lang["color"] or t["faint"]}"/>'
                   f'<text x="{x + 15}" y="{y}" font-size="11.5" fill="{t["text"]}">{esc(lang["name"])}</text>')
        x += 24 + len(lang["name"]) * 6.6
    out.append(icon("star", x, y - 12, 13, t["c3"]) + f'<text x="{x + 18}" y="{y}" font-size="11.5" fill="{t["muted"]}">{r["stargazerCount"]}</text>')
    x += 18 + 10 + len(str(r["stargazerCount"])) * 7
    out.append(icon("fork", x, y - 12, 13, t["muted"]) + f'<text x="{x + 18}" y="{y}" font-size="11.5" fill="{t["muted"]}">{r["forkCount"]}</text>')
    pushed = dt.datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))
    out.append(f'<text x="{w - 26}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{t["faint"]}">'
               f'pushed {MONTHS[pushed.month - 1]} {pushed.year}</text>')
    out.append("</svg>")
    return "".join(out)


# ------------------------------------------------------------------- main ----
CARDS = {
    "stats-overview": card_overview,
    "stats-activity": card_activity,
    "stats-languages": card_languages,
    "stats-mix": card_mix,
    "stats-heatmap": card_heatmap,
    "stats-weekday": card_weekday,
    "stats-years": card_years,
    "stats-prs": card_prs,
}


def projects_markup(repos: list[dict]) -> str:
    rows = ['<p align="center">']
    for i, r in enumerate(repos):
        rows.append(
            f'  <a href="{esc(r["url"])}"><picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="assets/repo-{i}-dark.svg">'
            f'<img width="49%" alt="{esc(r["name"])}" src="assets/repo-{i}-light.svg"></picture></a>'
        )
    rows.append("</p>")
    return "\n".join(rows)


def update_readme(path: Path, repos: list[dict]) -> bool:
    if not path.exists():
        return False
    txt = path.read_text(encoding="utf-8")
    pat = re.compile(r"(<!-- PROJECTS:START -->)(.*?)(<!-- PROJECTS:END -->)", re.S)
    if not pat.search(txt):
        print("README has no PROJECTS markers - skipped")
        return False
    new = pat.sub(lambda m: f"{m.group(1)}\n{projects_markup(repos)}\n{m.group(3)}", txt)
    if new != txt:
        path.write_text(new, encoding="utf-8")
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", action="store_true", help="use fake data (offline layout preview)")
    ap.add_argument("--out", default="assets")
    ap.add_argument("--readme", default="README.md")
    ap.add_argument("--no-readme", action="store_true")
    args = ap.parse_args()

    if args.sample:
        data = sample()
    else:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        login = os.environ.get("GH_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER")
        if not token or not login:
            sys.exit("GH_TOKEN and GH_USER are required (or use --sample)")
        data = fetch(login, token)

    a = analyse(data)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    for tname, t in PALETTES.items():
        for stem, fn in CARDS.items():
            (out / f"{stem}-{tname}.svg").write_text(fn(data, a, t), encoding="utf-8")
        for i, r in enumerate(a["featured"]):
            (out / f"repo-{i}-{tname}.svg").write_text(card_repo(r, t, a["today"]), encoding="utf-8")
    for stale in out.glob("repo-*-*.svg"):  # drop cards for repos that fell out of the top 6
        idx = int(stale.name.split("-")[1])
        if idx >= len(a["featured"]):
            stale.unlink()

    if not args.no_readme:
        update_readme(Path(args.readme), a["featured"])
    print(f"ok: {data['commits']} commits, {data['prs']} PRs, {len(a['featured'])} featured repos -> {out}")


if __name__ == "__main__":
    main()
