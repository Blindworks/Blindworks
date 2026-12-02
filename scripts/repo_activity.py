#!/usr/bin/env python3
"""
Erzeugt eine gestylte Aktivitäts-Karte (activity.svg) über alle eigenen
Repositories und verlinkt sie zwischen <!--ACTIVITY:START--> und
<!--ACTIVITY:END--> in README.md.

Konfiguration über Umgebungsvariablen:
  GH_TOKEN      Personal Access Token (Scope: repo, read:user) – Pflicht
  GH_USER       GitHub-Login (Default: Blindworks)
  DAYS_SHORT    kurzes Zeitfenster in Tagen (Default: 7)
  DAYS_LONG     langes Zeitfenster in Tagen (Default: 30)
  MAX_REPOS     max. Zeilen (Default: 8)
  PRIVATE_MODE  anonymize | hide | show (Default: anonymize)
  README_PATH   Pfad zur README (Default: README.md)
  SVG_PATH      Pfad der Karte (Default: activity.svg)
  TIMEZONE      Zeitzone für den Zeitstempel (Default: Europe/Berlin)

Keine externen Abhängigkeiten – nur Python-Standardbibliothek.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

API_URL = "https://api.github.com/graphql"
START = "<!--ACTIVITY:START-->"
END = "<!--ACTIVITY:END-->"

USER_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    id
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalIssueContributions
      restrictedContributionsCount
    }
  }
}
"""

REPOS_QUERY = """
query($login: String!, $author: ID!, $sinceShort: GitTimestamp!, $sinceLong: GitTimestamp!, $cursor: String) {
  user(login: $login) {
    repositories(first: 50, after: $cursor, ownerAffiliations: [OWNER, COLLABORATOR, ORGANIZATION_MEMBER],
                 orderBy: {field: PUSHED_AT, direction: DESC}, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        nameWithOwner
        url
        isPrivate
        isArchived
        pushedAt
        primaryLanguage { name color }
        defaultBranchRef {
          target {
            ... on Commit {
              short: history(since: $sinceShort, author: {id: $author}) { totalCount }
              long:  history(since: $sinceLong,  author: {id: $author}, first: 100) {
                totalCount
                nodes { committedDate }
              }
            }
          }
        }
        openPRs: pullRequests(states: OPEN) { totalCount }
        mergedPRs: pullRequests(states: MERGED, first: 50, orderBy: {field: UPDATED_AT, direction: DESC}) {
          nodes { mergedAt }
        }
      }
    }
  }
}
"""

# --------------------------------------------------------------------------- API


def env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def graphql(token: str, query: str, variables: dict) -> dict:
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "repo-activity-script",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"], indent=2))
    return payload["data"]


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def fetch(token: str, login: str, days_short: int, days_long: int, now: datetime):
    since_short = now - timedelta(days=days_short)
    since_long = now - timedelta(days=days_long)

    user = graphql(token, USER_QUERY, {"login": login, "from": iso(since_long), "to": iso(now)})["user"]
    author_id = user["id"]

    repos, cursor = [], None
    while True:
        data = graphql(token, REPOS_QUERY, {
            "login": login,
            "author": author_id,
            "sinceShort": iso(since_short),
            "sinceLong": iso(since_long),
            "cursor": cursor,
        })["user"]["repositories"]
        stop = False
        for node in data["nodes"]:
            pushed = parse_ts(node["pushedAt"])
            if pushed is None or pushed < since_long:
                stop = True
                break
            repos.append(node)
        if stop or not data["pageInfo"]["hasNextPage"]:
            break
        cursor = data["pageInfo"]["endCursor"]

    return user["contributionsCollection"], repos, since_long


# ----------------------------------------------------------------------- Daten

def build_rows(repos: list, since_long: datetime, now: datetime, private_mode: str,
               max_repos: int, days_long: int):
    rows = []
    for r in repos:
        if r["isArchived"]:
            continue
        target = (r.get("defaultBranchRef") or {}).get("target") or {}
        c_short = (target.get("short") or {}).get("totalCount", 0)
        long_hist = target.get("long") or {}
        c_long = long_hist.get("totalCount", 0)

        daily = [0] * days_long
        for n in long_hist.get("nodes") or []:
            d = parse_ts(n["committedDate"])
            if d:
                idx = days_long - 1 - int((now - d).total_seconds() // 86400)
                if 0 <= idx < days_long:
                    daily[idx] += 1

        merged = sum(
            1 for pr in r["mergedPRs"]["nodes"]
            if (m := parse_ts(pr["mergedAt"])) and m >= since_long
        )
        open_prs = r["openPRs"]["totalCount"]
        if c_long == 0 and merged == 0 and open_prs == 0:
            continue
        lang = r.get("primaryLanguage") or {}
        rows.append({
            "name": r["nameWithOwner"].split("/")[-1],
            "url": r["url"],
            "private": r["isPrivate"],
            "lang": lang.get("name") or "—",
            "lang_color": lang.get("color") or "#8b949e",
            "c_short": c_short,
            "c_long": c_long,
            "daily": daily,
            "open": open_prs,
            "merged": merged,
            "pushed": parse_ts(r["pushedAt"]),
        })

    active_total = len(rows)
    if private_mode == "hide":
        rows = [x for x in rows if not x["private"]]

    rows.sort(key=lambda x: (x["c_short"], x["c_long"], x["merged"]), reverse=True)
    rows = rows[:max_repos]

    n = 0
    for x in rows:
        if x["private"] and private_mode == "anonymize":
            n += 1
            x["name"] = f"Private project {chr(64 + n) if n <= 26 else n}"
            x["url"] = None
    return rows, active_total


def relative(dt: datetime | None, now: datetime) -> str:
    if dt is None:
        return "—"
    delta = now - dt
    if delta < timedelta(hours=1):
        return "just now"
    if delta < timedelta(days=1):
        return f"{int(delta.total_seconds() // 3600)}h ago"
    d = delta.days
    return "yesterday" if d == 1 else f"{d}d ago"


# ------------------------------------------------------------------------- SVG

W = 840
PAD = 24

CSS = """
<style>
  .card   { fill: #ffffff; stroke: #d0d7de; }
  .tile   { fill: #f6f8fa; stroke: #d8dee4; }
  .t1     { fill: #1f2328; }
  .t2     { fill: #59636e; }
  .t3     { fill: #818b98; }
  .line   { stroke: #d8dee4; }
  .track  { fill: #eaeef2; }
  .rowbg  { fill: #f6f8fa; }
  .pill-o { fill: #dafbe1; } .pill-o-t { fill: #1a7f37; }
  .pill-m { fill: #fbefff; } .pill-m-t { fill: #8250df; }
  @media (prefers-color-scheme: dark) {
    .card   { fill: #0d1117; stroke: #30363d; }
    .tile   { fill: #161b22; stroke: #30363d; }
    .t1     { fill: #e6edf3; }
    .t2     { fill: #9198a1; }
    .t3     { fill: #6e7681; }
    .line   { stroke: #21262d; }
    .track  { fill: #21262d; }
    .rowbg  { fill: #161b22; }
    .pill-o { fill: rgba(46,160,67,0.15); }  .pill-o-t { fill: #3fb950; }
    .pill-m { fill: rgba(163,113,247,0.15); } .pill-m-t { fill: #a371f7; }
  }
  text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }
  .mono { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace; }
  .fade { animation: fade .6s ease-out backwards; }
  .grow { transform-box: fill-box; transform-origin: left; animation: grow .9s cubic-bezier(.2,.8,.2,1) backwards; }
  .pulse { animation: pulse 2s ease-in-out infinite; }
  @keyframes fade  { from { opacity: 0; } }
  @keyframes grow  { from { transform: scaleX(0); } }
  @keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: .35; } }
</style>
"""

DEFS = """
<defs>
  <linearGradient id="brand" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#7c3aed"/><stop offset="1" stop-color="#06b6d4"/>
  </linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#6366f1"/><stop offset="1" stop-color="#22d3ee"/>
  </linearGradient>
  <linearGradient id="hot" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#f97316"/><stop offset="1" stop-color="#ef4444"/>
  </linearGradient>
  <linearGradient id="spark" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#22d3ee" stop-opacity=".35"/><stop offset="1" stop-color="#22d3ee" stop-opacity="0"/>
  </linearGradient>
</defs>
"""

# Icons: 16×16, Strichzeichnungen (stroke = currentColor wird per Attribut gesetzt)


def icon(kind: str, x: float, y: float, color: str, size: float = 16) -> str:
    s = size / 16
    g = (f'<g transform="translate({x},{y}) scale({s})" fill="none" stroke="{color}" '
         f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">')
    body = {
        "commit": '<circle cx="8" cy="8" r="2.8"/><path d="M1 8h4.2M10.8 8H15"/>',
        "pr": ('<circle cx="4" cy="3.2" r="1.7"/><circle cx="4" cy="12.8" r="1.7"/>'
               '<circle cx="12" cy="12.8" r="1.7"/><path d="M4 4.9v6.2M12 11.1V6.5a2 2 0 0 0-2-2H7.5"/>'
               '<path d="M9 3 7.3 4.5 9 6"/>'),
        "review": '<path d="M1.2 8S3.7 3.2 8 3.2 14.8 8 14.8 8 12.3 12.8 8 12.8 1.2 8 1.2 8Z"/><circle cx="8" cy="8" r="2.1"/>',
        "issue": '<circle cx="8" cy="8" r="6.3"/><circle cx="8" cy="8" r="1.2" fill="' + color + '"/>',
        "repo": ('<path d="M3 13.5V3a1.5 1.5 0 0 1 1.5-1.5H13v10H4.5A1.5 1.5 0 0 0 3 13a1.5 1.5 0 0 0 1.5 1.5H13"/>'
                 '<path d="M6 1.5v5l1.5-1 1.5 1v-5"/>'),
        "lock": '<rect x="3" y="7" width="10" height="7.5" rx="1.6"/><path d="M5.3 7V5a2.7 2.7 0 0 1 5.4 0v2"/>',
        "bolt": '<path d="M9 1.5 3.5 9H8l-1 5.5L12.5 7H8l1-5.5Z"/>',
        "clock": '<circle cx="8" cy="8" r="6.3"/><path d="M8 4.5V8l2.4 1.6"/>',
        "merge": ('<circle cx="4" cy="3.2" r="1.7"/><circle cx="4" cy="12.8" r="1.7"/><circle cx="12" cy="8" r="1.7"/>'
                  '<path d="M4 4.9v6.2M4.6 4.8C5.6 7 7.6 8 10.3 8"/>'),
        "flame": '<path d="M8 1.8c.6 2.3 3.6 3.6 3.6 7a3.6 3.6 0 0 1-7.2 0c0-1.6.8-2.6 1.6-3.3.1 1.1.6 1.8 1.3 2.1C7 5.6 7.4 3.4 8 1.8Z"/>',
    }[kind]
    return g + body + "</g>"


def fmt_num(n: int) -> str:
    return f"{n/1000:.1f}k" if n >= 10000 else f"{n:,}".replace(",", ".")


def sparkline(daily: list, x: float, y: float, w: float, h: float) -> str:
    m = max(daily) if daily and max(daily) > 0 else 1
    n = len(daily)
    step = w / (n - 1) if n > 1 else w
    pts = [(x + i * step, y + h - (v / m) * h) for i, v in enumerate(daily)]
    line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    area = f"M{x:.1f},{y + h:.1f} L" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + f" L{x + w:.1f},{y + h:.1f} Z"
    last_x, last_y = pts[-1]
    return (f'<path d="{area}" fill="url(#spark)"/>'
            f'<polyline points="{line}" fill="none" stroke="#22d3ee" stroke-width="1.6" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.4" fill="#22d3ee"/>')


def pill(x: float, y: float, kind: str, value: int, label_icon: str) -> tuple[str, float]:
    text = str(value)
    w = 30 + 7.2 * len(text)
    cls, tcls, color = ("pill-o", "pill-o-t", "#3fb950") if kind == "o" else ("pill-m", "pill-m-t", "#a371f7")
    svg = (f'<rect x="{x}" y="{y}" width="{w:.1f}" height="22" rx="11" class="{cls}"/>'
           + icon(label_icon, x + 8, y + 5, color, 12)
           + f'<text x="{x + 24}" y="{y + 15.5}" font-size="12" font-weight="600" class="{tcls}">{text}</text>')
    return svg, w


def render_svg(stats: dict, rows: list, active_total: int, days_short: int, days_long: int,
               now: datetime, now_local: datetime, login: str) -> str:
    total_commits = stats["totalCommitContributions"] + stats["restrictedContributionsCount"]
    kpis = [
        ("commit", "#6366f1", total_commits, "Commits"),
        ("pr", "#3fb950", stats["totalPullRequestContributions"], "Pull requests"),
        ("review", "#f59e0b", stats["totalPullRequestReviewContributions"], "Reviews"),
        ("issue", "#ec4899", stats["totalIssueContributions"], "Issues"),
        ("repo", "#06b6d4", active_total, "Active repos"),
    ]

    header_h = 84
    kpi_y, kpi_h = header_h, 86
    list_y = kpi_y + kpi_h + 28
    row_h = 58
    col_head_h = 26
    body_h = max(len(rows), 1) * row_h
    footer_h = 40
    H = list_y + col_head_h + body_h + footer_h

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="GitHub activity of {escape(login)}">', CSS, DEFS]
    out.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" class="card"/>')
    # Akzentlinie oben
    out.append(f'<clipPath id="cardclip"><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16"/></clipPath>'
               f'<rect x="0" y="0" width="{W}" height="4" fill="url(#brand)" clip-path="url(#cardclip)"/>')

    # ---- Header
    out.append(f'<g class="fade">'
               f'<rect x="{PAD}" y="24" width="40" height="40" rx="12" fill="url(#brand)"/>'
               + icon("bolt", PAD + 10, 34, "#ffffff", 20) +
               f'<text x="{PAD + 54}" y="42" font-size="19" font-weight="700" class="t1">What\'s happening right now</text>'
               f'<text x="{PAD + 54}" y="61" font-size="12.5" class="t2">Activity across all repositories · last {days_long} days</text>'
               f'</g>')
    # Live-Badge
    lx = W - PAD - 74
    out.append(f'<g class="fade"><rect x="{lx}" y="32" width="74" height="24" rx="12" class="pill-o"/>'
               f'<circle cx="{lx + 15}" cy="44" r="4" fill="#3fb950" class="pulse"/>'
               f'<text x="{lx + 26}" y="48.5" font-size="11.5" font-weight="700" letter-spacing=".6" class="pill-o-t">LIVE</text></g>')

    # ---- KPI-Kacheln
    gap = 12
    tw = (W - 2 * PAD - gap * (len(kpis) - 1)) / len(kpis)
    for i, (ic, col, val, label) in enumerate(kpis):
        tx = PAD + i * (tw + gap)
        out.append(f'<g class="fade" style="animation-delay:{0.08 * i + 0.1:.2f}s">'
                   f'<rect x="{tx:.1f}" y="{kpi_y}" width="{tw:.1f}" height="{kpi_h - 8}" rx="12" class="tile"/>'
                   f'<rect x="{tx + 14:.1f}" y="{kpi_y + 14}" width="28" height="28" rx="8" fill="{col}" fill-opacity=".14"/>'
                   + icon(ic, tx + 20, kpi_y + 20, col, 16) +
                   f'<text x="{tx + tw - 14:.1f}" y="{kpi_y + 36}" text-anchor="end" font-size="24" font-weight="700" class="t1">{fmt_num(val)}</text>'
                   f'<text x="{tx + 14:.1f}" y="{kpi_y + 64}" font-size="12" class="t2">{label}</text>'
                   f'</g>')

    # ---- Spaltenköpfe
    cx_name, cx_bar, cx_spark, cx_pr, cx_push = PAD + 14, 290, 452, 612, W - PAD - 14
    bar_w, spark_w = 140, 140
    hy = list_y + 16
    out.append(f'<g class="fade" style="animation-delay:.45s">'
               f'<text x="{PAD}" y="{list_y - 8}" font-size="13" font-weight="700" class="t1">Most active repositories</text>'
               f'<text x="{cx_name}" y="{hy}" font-size="10.5" font-weight="600" letter-spacing=".8" class="t3">REPOSITORY</text>'
               f'<text x="{cx_bar}" y="{hy}" font-size="10.5" font-weight="600" letter-spacing=".8" class="t3">COMMITS · {days_short}D</text>'
               f'<text x="{cx_spark}" y="{hy}" font-size="10.5" font-weight="600" letter-spacing=".8" class="t3">TREND · {days_long}D</text>'
               f'<text x="{cx_pr}" y="{hy}" font-size="10.5" font-weight="600" letter-spacing=".8" class="t3">PULL REQUESTS</text>'
               f'<text x="{cx_push}" y="{hy}" text-anchor="end" font-size="10.5" font-weight="600" letter-spacing=".8" class="t3">LAST PUSH</text>'
               f'</g>')

    # ---- Zeilen
    y0 = list_y + col_head_h
    max_short = max([x["c_short"] for x in rows] + [1])
    if not rows:
        out.append(f'<text x="{W / 2}" y="{y0 + 34}" text-anchor="middle" font-size="13" class="t2">'
                   f'No activity in the last {days_long} days.</text>')
    for i, x in enumerate(rows):
        ry = y0 + i * row_h
        delay = 0.5 + 0.07 * i
        g = [f'<g class="fade" style="animation-delay:{delay:.2f}s">']
        if i % 2 == 0:
            g.append(f'<rect x="{PAD}" y="{ry + 3}" width="{W - 2 * PAD}" height="{row_h - 6}" rx="10" class="rowbg"/>')
        # Name + Lock + HOT
        nx = cx_name
        if x["private"]:
            g.append(icon("lock", nx, ry + 13, "#d29922", 14))
            nx += 20
        name = x["name"] if len(x["name"]) <= 24 else x["name"][:23] + "…"
        g.append(f'<text x="{nx}" y="{ry + 25}" font-size="14" font-weight="600" class="t1">{escape(name)}</text>')
        if x["c_short"] >= 15:
            hx = nx + 8.1 * len(name) + 10
            g.append(f'<rect x="{hx:.1f}" y="{ry + 12}" width="44" height="17" rx="8.5" fill="url(#hot)"/>'
                     + icon("flame", hx + 5, ry + 14.5, "#ffffff", 12) +
                     f'<text x="{hx + 19:.1f}" y="{ry + 24.5}" font-size="9.5" font-weight="800" letter-spacing=".5" fill="#ffffff">HOT</text>')
        # Sprache
        g.append(f'<circle cx="{cx_name + 5}" cy="{ry + 41}" r="5" fill="{escape(x["lang_color"])}"/>'
                 f'<text x="{cx_name + 15}" y="{ry + 45}" font-size="12" class="t2">{escape(x["lang"])}</text>')
        # Balken 7 Tage
        frac = x["c_short"] / max_short
        g.append(f'<rect x="{cx_bar}" y="{ry + 24}" width="{bar_w}" height="8" rx="4" class="track"/>')
        if x["c_short"] > 0:
            g.append(f'<rect x="{cx_bar}" y="{ry + 24}" width="{max(8, bar_w * frac):.1f}" height="8" rx="4" '
                     f'fill="url(#bar)" class="grow" style="animation-delay:{delay + .1:.2f}s"/>')
        g.append(f'<text x="{cx_bar}" y="{ry + 47}" font-size="12" class="t2 mono">'
                 f'<tspan class="t1" font-weight="700">{x["c_short"]}</tspan> / {x["c_long"]} in {days_long}d</text>')
        # Sparkline
        g.append(sparkline(x["daily"], cx_spark, ry + 14, spark_w - 10, 28))
        # PR-Pillen
        p1, w1 = pill(cx_pr, ry + 18, "o", x["open"], "pr")
        p2, _ = pill(cx_pr + w1 + 6, ry + 18, "m", x["merged"], "merge")
        g.append(p1 + p2)
        # Letzter Push
        g.append(icon("clock", cx_push - 6.5 * len(relative(x["pushed"], now)) - 18, ry + 22, "#818b98", 12)
                 + f'<text x="{cx_push}" y="{ry + 32}" text-anchor="end" font-size="12" class="t2">'
                   f'{relative(x["pushed"], now)}</text>')
        g.append("</g>")
        out.append("".join(g))

    # ---- Footer
    fy = H - 16
    out.append(f'<line x1="{PAD}" y1="{H - footer_h + 4}" x2="{W - PAD}" y2="{H - footer_h + 4}" class="line"/>')
    out.append(f'<g class="fade" style="animation-delay:.9s">'
               f'<rect x="{PAD}" y="{fy - 8}" width="10" height="4" rx="2" fill="url(#bar)"/>'
               f'<text x="{PAD + 16}" y="{fy - 2}" font-size="11" class="t3">Commits on default branches · '
               f'open <tspan fill="#3fb950">●</tspan>  merged <tspan fill="#a371f7">●</tspan> pull requests</text>'
               f'<text x="{W - PAD}" y="{fy - 2}" text-anchor="end" font-size="11" class="t3">'
               f'Updated {now_local.strftime("%d %b %Y, %H:%M %Z")}</text></g>')
    out.append("</svg>")
    return "\n".join(out)


def readme_block(rows: list, svg_path: str) -> str:
    links = " · ".join(f"[{escape(x['name'])}]({x['url']})" for x in rows if x.get("url"))
    block = [
        '<p align="center">',
        f'  <img src="{svg_path}" alt="Repository activity" width="100%" />',
        "</p>",
    ]
    if links:
        block += ["", f'<p align="center"><sub>{links}</sub></p>']
    return "\n".join(block)


def inject(readme_path: str, block: str) -> bool:
    with open(readme_path, encoding="utf-8") as f:
        content = f.read()
    if START not in content or END not in content:
        raise SystemExit(f"Marker {START} / {END} fehlen in {readme_path}")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    new = pattern.sub(lambda _: f"{START}\n{block}\n{END}", content)
    if new == content:
        return False
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(new)
    return True


def main() -> int:
    token = os.environ.get("GH_TOKEN")
    if not token:
        print("GH_TOKEN fehlt", file=sys.stderr)
        return 1
    login = os.environ.get("GH_USER", "Blindworks")
    days_short = env_int("DAYS_SHORT", 7)
    days_long = env_int("DAYS_LONG", 30)
    max_repos = env_int("MAX_REPOS", 8)
    private_mode = os.environ.get("PRIVATE_MODE", "anonymize").lower()
    readme = os.environ.get("README_PATH", "README.md")
    svg_path = os.environ.get("SVG_PATH", "activity.svg")
    tz_name = os.environ.get("TIMEZONE", "Europe/Berlin")

    now = datetime.now(timezone.utc)
    now_local = now.astimezone(ZoneInfo(tz_name)) if ZoneInfo else now

    stats, repos, since_long = fetch(token, login, days_short, days_long, now)
    rows, active_total = build_rows(repos, since_long, now, private_mode, max_repos, days_long)

    svg = render_svg(stats, rows, active_total, days_short, days_long, now, now_local, login)
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    changed = inject(readme, readme_block(rows, svg_path))
    print(f"{svg_path} geschrieben, README {'aktualisiert' if changed else 'unverändert'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
