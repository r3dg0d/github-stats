#!/usr/bin/env python3
"""Self-hosted GitHub stats cards: GitHub GraphQL API in, static SVG files out.

  python3 stats.py                      # fetch and render into generated/
  python3 stats.py --fixture FILE.json  # render from saved data (no network)
  python3 stats.py --dump FILE.json     # fetch and also save the raw data

Standard library only. Needs $GITHUB_TOKEN (in Actions, the workflow's own token).
Only public data is used: repositories are queried with privacy: PUBLIC, and the
workflow token cannot see private contributions. Nothing here talks to a third party.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

LOGIN = os.environ.get("STATS_USER", "r3dg0d")
OUT = Path(__file__).resolve().parent / "generated"

# Palette: iNiR's generated Material scheme, same tokens as r3dg0d.github.io
BG = "#0a0a0a"
BG2 = "#141414"
LINE = "#262626"
TEXT = "#ededed"
TEXT2 = "#a1a1a1"
TEXT3 = "#8c8c8c"
ACCENT = "#75a8dc"
CONTAINER = "#122c4a"
SERIES = ["#75a8dc", "#3174c2", "#bb92d8", "#76b17c", "#d9c27a", "#df8184"]
OTHER = "#3a3a3a"
SANS = "'Google Sans Flex','Inter',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"
DISPLAY = "'Space Grotesk','Google Sans Flex','Inter',system-ui,sans-serif"
MONO = "'JetBrains Mono',ui-monospace,'SFMono-Regular',Consolas,monospace"

QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    login
    followers { totalCount }
    repositories(first: 100, after: $cursor, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        name isArchived stargazerCount forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def gql(query: str, variables: dict) -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": f"{LOGIN}-github-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch() -> dict:
    repos, cursor, user = [], None, None
    while True:
        user = gql(QUERY, {"login": LOGIN, "cursor": cursor})["user"]
        page = user["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    user["repositories"]["nodes"] = repos
    return user


def summarize(user: dict, today: dt.date | None = None) -> dict:
    repos = user["repositories"]["nodes"]
    langs: dict[str, int] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = user["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    if today is None:
        today = dt.date.fromisoformat(days[-1]["date"]) if days else dt.date.today()
    # streaks: today without contributions yet does not break the current streak
    cur = longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    for d in reversed(days):
        if d["contributionCount"]:
            cur += 1
        elif d["date"] == today.isoformat() and cur == 0:
            continue
        else:
            break
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cc["contributionCalendar"]["weeks"]]
    return {
        "login": user["login"],
        "repos": user["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos),
        "followers": user["followers"]["totalCount"],
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "reviews": cc["totalPullRequestReviewContributions"],
        "streak": cur,
        "longest": longest,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "weeks": weeks,
        "first_day": days[0]["date"] if days else None,
        "last_day": days[-1]["date"] if days else None,
    }


# ---------- SVG ----------

def frame(w: int, h: int, title: str, label: str, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title><desc id="d">{escape(label)}</desc>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG2}"/><stop offset="1" stop-color="{BG}"/></linearGradient>
  <radialGradient id="glow" cx="1" cy="0" r="0.9"><stop offset="0" stop-color="#3174c2" stop-opacity=".22"/><stop offset="1" stop-color="#3174c2" stop-opacity="0"/></radialGradient>
</defs>
<style>
  .t{{font:500 11px {MONO};letter-spacing:.08em;fill:{TEXT2}}}
  .v{{font:600 26px {DISPLAY};fill:{TEXT};letter-spacing:-.02em}}
  .va{{font:600 26px {DISPLAY};fill:{ACCENT};letter-spacing:-.02em}}
  .k{{font:400 12.5px {SANS};fill:{TEXT2}}}
  .s{{font:400 11px {MONO};fill:{TEXT3}}}
  .l{{font:500 12.5px {SANS};fill:{TEXT}}}
  .n{{font:400 11px {MONO};fill:{TEXT3}}}
</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22" fill="url(#bg)" stroke="{LINE}"/>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22" fill="url(#glow)"/>
<g transform="translate(24 30)">
  <rect width="22" height="22" rx="6" y="-15" fill="{CONTAINER}"/>
  <rect x="4" y="-9" width="3.4" height="10" rx="1.4" fill="{ACCENT}" fill-opacity=".38"/>
  <rect x="9.3" y="-11" width="3.4" height="14" rx="1.4" fill="{ACCENT}"/>
  <rect x="14.6" y="-9" width="3.4" height="10" rx="1.4" fill="{ACCENT}" fill-opacity=".38"/>
  <text x="32" class="t">{escape(title.upper())}</text>
</g>
{body}
</svg>
"""


def fmt(n: int) -> str:
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 10000 else f"{n:,}"


def overview_svg(s: dict) -> str:
    w, h = 480, 210
    cells = [
        ("contributions", s["contributions"], "last 12 months", True),
        ("commits", s["commits"], "last 12 months", False),
        ("current streak", s["streak"], f"longest {s['longest']} days", False),
        ("public repos", s["repos"], f"{fmt(s['stars'])} stars · {fmt(s['forks'])} forks", False),
        ("pull requests", s["prs"], f"{fmt(s['reviews'])} reviews", False),
        ("issues", s["issues"], "last 12 months", False),
    ]
    parts = []
    for i, (k, v, sub, accent) in enumerate(cells):
        x = 24 + (i % 3) * 148
        y = 80 + (i // 3) * 68
        unit = " d" if k == "current streak" else ""
        parts.append(
            f'<text x="{x}" y="{y}" class="{"va" if accent else "v"}">{fmt(v)}{unit}</text>'
            f'<text x="{x}" y="{y + 19}" class="k">{escape(k)}</text>'
            f'<text x="{x}" y="{y + 35}" class="s">{escape(sub)}</text>')
    label = (f"{s['contributions']} contributions and {s['commits']} commits in the last year, "
             f"{s['streak']}-day current streak (longest {s['longest']}), {s['repos']} public repositories, "
             f"{s['stars']} stars, {s['prs']} pull requests, {s['issues']} issues.")
    return frame(w, h, f"{s['login']} · GitHub", label, "\n".join(parts))


def languages_svg(s: dict) -> str:
    w, h = 480, 210
    top = s["langs"][:6]
    rest = sum(v for _, v in s["langs"][6:])
    total = sum(v for _, v in s["langs"]) or 1
    items = [(n, v, SERIES[i]) for i, (n, v) in enumerate(top)] + ([("Other", rest, OTHER)] if rest else [])
    bar_w, x = w - 48, 24.0
    segs = []
    for n, v, c in items:
        sw = max(bar_w * v / total - 3, 2)
        segs.append(f'<rect x="{x:.1f}" y="62" width="{sw:.1f}" height="8" rx="2" fill="{c}"/>')
        x += sw + 3
    legend = []
    for i, (n, v, c) in enumerate(items):
        lx = 24 + (i % 2) * 220
        ly = 102 + (i // 2) * 26
        legend.append(f'<circle cx="{lx + 4}" cy="{ly - 4}" r="4" fill="{c}"/>'
                      f'<text x="{lx + 16}" y="{ly}" class="l">{escape(n)}</text>'
                      f'<text x="{lx + 200}" y="{ly}" class="n" text-anchor="end">{100 * v / total:.1f}%</text>')
    label = "Languages by code size across public repositories: " + ", ".join(
        f"{n} {100 * v / total:.1f}%" for n, v, _ in items) + "."
    return frame(w, h, "Languages · public repos", label, "\n".join(segs + legend))


def activity_svg(s: dict) -> str:
    w, h = 976, 170
    weeks = s["weeks"][-53:]
    peak = max(weeks) if weeks and max(weeks) else 1
    n = len(weeks)
    gap, x0, base, top = 4, 24, 136, 56
    bw = (w - 48 - gap * (n - 1)) / max(n, 1)
    bars = []
    for i, v in enumerate(weeks):
        bh = max((base - top) * v / peak, 2 if v else 1)
        op = 1 if v else .5
        c = ACCENT if v else LINE
        bars.append(f'<rect x="{x0 + i * (bw + gap):.1f}" y="{base - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="{c}" fill-opacity="{op}"/>')
    start = s["first_day"] or ""
    head = (f'<text x="{w - 24}" y="30" class="n" text-anchor="end">{fmt(s["contributions"])} contributions · '
            f'peak {peak}/week</text>'
            f'<text x="24" y="156" class="n">{escape(start)}</text>'
            f'<text x="{w - 24}" y="156" class="n" text-anchor="end">{escape(s["last_day"] or "")}</text>')
    label = (f"Weekly public contributions over the last year, {s['contributions']} in total, "
             f"peak {peak} in one week.")
    return frame(w, h, "Contributions · last 12 months", label, head + "\n".join(bars))


def main(argv: list[str]) -> int:
    if "--fixture" in argv:
        user = json.loads(Path(argv[argv.index("--fixture") + 1]).read_text())
    else:
        user = fetch()
        if "--dump" in argv:
            Path(argv[argv.index("--dump") + 1]).write_text(json.dumps(user, indent=1))
    s = summarize(user)
    OUT.mkdir(exist_ok=True)
    for name, svg in (("overview", overview_svg(s)), ("languages", languages_svg(s)), ("activity", activity_svg(s))):
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
    stats = {k: v for k, v in s.items() if k not in ("weeks",)}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(f"rendered {OUT.name}/: {s['contributions']} contributions, {s['repos']} repos, {len(s['langs'])} languages")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
