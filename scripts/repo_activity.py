#!/usr/bin/env python3
"""
Erzeugt eine Aktivitäts-Tabelle über alle eigenen Repositories und schreibt
sie zwischen die Marker <!--ACTIVITY:START--> und <!--ACTIVITY:END--> in README.md.

Konfiguration über Umgebungsvariablen:
  GH_TOKEN      Personal Access Token (Scope: repo, read:user) – Pflicht
  GH_USER       GitHub-Login (Default: Blindworks)
  DAYS_SHORT    kurzes Zeitfenster in Tagen (Default: 7)
  DAYS_LONG     langes Zeitfenster in Tagen (Default: 30)
  MAX_REPOS     max. Zeilen in der Tabelle (Default: 10)
  PRIVATE_MODE  anonymize | hide | show (Default: anonymize)
  README_PATH   Pfad zur README (Default: README.md)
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
        primaryLanguage { name }
        defaultBranchRef {
          target {
            ... on Commit {
              short: history(since: $sinceShort, author: {id: $author}) { totalCount }
              long:  history(since: $sinceLong,  author: {id: $author}) { totalCount }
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


def relative(dt: datetime | None, now: datetime) -> str:
    if dt is None:
        return "–"
    delta = now - dt
    if delta < timedelta(hours=1):
        return "just now"
    if delta < timedelta(days=1):
        h = int(delta.total_seconds() // 3600)
        return f"{h}h ago"
    d = delta.days
    return "yesterday" if d == 1 else f"{d} days ago"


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
            # Liste ist nach pushedAt sortiert – ältere Repos interessieren nicht mehr
            if pushed is None or pushed < since_long:
                stop = True
                break
            repos.append(node)
        if stop or not data["pageInfo"]["hasNextPage"]:
            break
        cursor = data["pageInfo"]["endCursor"]

    return user["contributionsCollection"], repos, since_long


def build_rows(repos: list, since_long: datetime, now: datetime, private_mode: str, max_repos: int):
    rows = []
    for r in repos:
        if r["isArchived"]:
            continue
        target = (r.get("defaultBranchRef") or {}).get("target") or {}
        c_short = (target.get("short") or {}).get("totalCount", 0)
        c_long = (target.get("long") or {}).get("totalCount", 0)
        merged = sum(
            1 for pr in r["mergedPRs"]["nodes"]
            if (m := parse_ts(pr["mergedAt"])) and m >= since_long
        )
        open_prs = r["openPRs"]["totalCount"]
        if c_long == 0 and merged == 0 and open_prs == 0:
            continue
        rows.append({
            "name": r["nameWithOwner"],
            "url": r["url"],
            "private": r["isPrivate"],
            "lang": (r.get("primaryLanguage") or {}).get("name") or "–",
            "c_short": c_short,
            "c_long": c_long,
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
            x["label"] = f"🔒 Private project {chr(64 + n) if n <= 26 else n}"
        elif x["private"]:
            x["label"] = f"🔒 [{x['name'].split('/')[-1]}]({x['url']})"
        else:
            x["label"] = f"[{x['name'].split('/')[-1]}]({x['url']})"
    return rows, active_total


def heat(n: int) -> str:
    if n >= 30:
        return "🔥🔥🔥"
    if n >= 15:
        return "🔥🔥"
    if n >= 5:
        return "🔥"
    return ""


def render(stats: dict, rows: list, active_total: int, days_short: int, days_long: int, now_local: datetime) -> str:
    total_commits = stats["totalCommitContributions"] + stats["restrictedContributionsCount"]
    lines = [
        f"### ⚡ What's happening right now (last {days_long} days)",
        "",
        "| Commits | Pull Requests | Reviews | Issues | Active repos |",
        "|:---:|:---:|:---:|:---:|:---:|",
        f"| **{total_commits}** | **{stats['totalPullRequestContributions']}** | "
        f"**{stats['totalPullRequestReviewContributions']}** | **{stats['totalIssueContributions']}** | **{active_total}** |",
        "",
    ]
    if rows:
        lines += [
            f"| Repository | Language | Commits {days_short}d | Commits {days_long}d | Open PRs | Merged PRs {days_long}d | Last push |",
            "|:---|:---|---:|---:|---:|---:|:---|",
        ]
        for x in rows:
            lines.append(
                f"| {x['label']} | {x['lang']} | {(str(x['c_short']) + ' ' + heat(x['c_short'])).strip()} | {x['c_long']} | "
                f"{x['open']} | {x['merged']} | {relative(x['pushed'], datetime.now(timezone.utc))} |"
            )
    else:
        lines.append("_No activity in this period._")
    lines += [
        "",
        f"<sub>Commits counted on default branches. Auto-updated "
        f"{now_local.strftime('%Y-%m-%d %H:%M %Z')}.</sub>",
    ]
    return "\n".join(lines)


def inject(readme_path: str, block: str) -> bool:
    with open(readme_path, encoding="utf-8") as f:
        content = f.read()
    if START not in content or END not in content:
        raise SystemExit(f"Marker {START} / {END} fehlen in {readme_path}")
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    new = pattern.sub(f"{START}\n{block}\n{END}", content)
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
    max_repos = env_int("MAX_REPOS", 10)
    private_mode = os.environ.get("PRIVATE_MODE", "anonymize").lower()
    readme = os.environ.get("README_PATH", "README.md")
    tz_name = os.environ.get("TIMEZONE", "Europe/Berlin")

    now = datetime.now(timezone.utc)
    now_local = now.astimezone(ZoneInfo(tz_name)) if ZoneInfo else now

    stats, repos, since_long = fetch(token, login, days_short, days_long, now)
    rows, active_total = build_rows(repos, since_long, now, private_mode, max_repos)
    block = render(stats, rows, active_total, days_short, days_long, now_local)
    changed = inject(readme, block)
    print(block)
    print(f"\nREADME {'aktualisiert' if changed else 'unverändert'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
