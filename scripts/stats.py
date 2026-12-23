#!/usr/bin/env python3
"""Render the profile stats card from GitHub's own API.

Self-generated on purpose: the popular public stats services are shared by
thousands of profiles and regularly rate-limit, which shows up as a broken
image or an error card. This runs in this repo's workflow every 12 hours and
commits the SVG, so the card can't break.

Languages are ranked by code size across public, non-fork repositories,
excluding markup (HTML, CSS) and notebooks: generated pages and notebook
output would otherwise swamp the languages actually written by hand. The card
says so.

    GITHUB_TOKEN=... python scripts/stats.py --user JSA-Masterchief --out dist/stats.svg
"""
import argparse
import base64
import datetime
import io
import json
import os
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE = {"HTML", "CSS", "SCSS", "Jupyter Notebook"}

QUERY = """
query($login:String!){ user(login:$login){
  contributionsCollection{ contributionCalendar{ totalContributions } }
  repositories(ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC, first:100){
    totalCount
    nodes{ stargazerCount languages(first:12, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name } } } }
  }
}}"""


def token():
    t = os.environ.get("GITHUB_TOKEN")
    if t:
        return t
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": "bearer " + token(), "User-Agent": "profile-stats-card"},
    )
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        raise SystemExit("GitHub API error: %s" % data["errors"])
    u = data["data"]["user"]
    repos = u["repositories"]
    langs = {}
    for r in repos["nodes"]:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            if name not in EXCLUDE:
                langs[name] = langs.get(name, 0) + e["size"]
    return {
        "contributions": u["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "repos": repos["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos["nodes"]),
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
    }


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render(s):
    font = base64.b64encode(io.open(os.path.join(ROOT, "assets", "fonts", "instrument-serif-normal.woff2"), "rb").read()).decode()
    W, H = 1200, 300
    BG, INK, INK2, INK3, BRASS = "#09090b", "#ece7dd", "#a39e94", "#6d695f", "#c9a45c"
    TONES = ["#c9a45c", "#a8864a", "#87693a", "#6b5530", "#574628"]

    stats = [(s["contributions"], "contributions, last 12 months"),
             (s["repos"], "public repositories"),
             (s["stars"], "stars")]
    cols = ""
    for i, (n, label) in enumerate(stats):
        x = 56 + i * 300
        cols += (f'<text class="serif" x="{x}" y="138" font-size="72" letter-spacing="-2" fill="{INK}">{n:,}</text>'
                 f'<text class="mono" x="{x + 2}" y="166" font-size="13" letter-spacing="1.2" fill="{INK3}">{esc(label.upper())}</text>')

    # language bar: top five, the rest as "other"
    total = sum(b for _, b in s["langs"]) or 1
    top = s["langs"][:5]
    other = total - sum(b for _, b in top)
    parts = [(n, b) for n, b in top] + ([("Other", other)] if other > 0 else [])
    bx, by, bw, bh = 56, 214, W - 112, 8
    bar, legend, x, lx = "", "", bx, bx
    for i, (name, b) in enumerate(parts):
        w = bw * b / total
        color = TONES[i] if i < len(TONES) else "#2b2720"
        # static on purpose: a grow-in animation was seen frozen mid-way,
        # leaving gaps that make the bar look broken
        bar += f'<rect x="{x:.1f}" y="{by}" width="{max(w - 2, 1):.1f}" height="{bh}" rx="2" fill="{color}"/>'
        x += w
        label = f"{name} {100 * b / total:.0f}%"
        legend += (f'<circle cx="{lx + 4}" cy="{by + 34}" r="4" fill="{color}"/>'
                   f'<text class="mono" x="{lx + 14}" y="{by + 38}" font-size="13" fill="{INK2}">{esc(label)}</text>')
        lx += 22 + 8.2 * len(label)

    updated = datetime.datetime.now(datetime.timezone.utc).strftime("%d %b %Y")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img"
  aria-label="{s["contributions"]} contributions in the last 12 months, {s["repos"]} public repositories, {s["stars"]} stars.">
<title>GitHub at a glance</title>
<style>
  @font-face {{ font-family: IS; src: url(data:font/woff2;base64,{font}) format("woff2"); }}
  .serif {{ font-family: IS, Georgia, serif; }}
  .mono {{ font-family: "JetBrains Mono", Consolas, "SF Mono", Menlo, monospace; }}
</style>
<clipPath id="f"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<g clip-path="url(#f)">
  <rect width="{W}" height="{H}" fill="{BG}"/>
  <circle cx="60" cy="49" r="3.5" fill="{BRASS}"/>
  <text class="mono" x="74" y="54" font-size="13" letter-spacing="2.6" fill="{INK2}">ON GITHUB</text>
  <text class="mono" x="{W - 56}" y="54" font-size="12" letter-spacing="1" fill="{INK3}" text-anchor="end">updated {updated} · regenerated every 12h</text>
  {cols}
  <line x1="56" y1="194" x2="{W - 56}" y2="194" stroke="{INK}" stroke-opacity=".08"/>
  {bar}
  {legend}
  <text class="mono" x="{W - 56}" y="{by + 38}" font-size="11" fill="{INK3}" text-anchor="end">by code size · public repos · excludes markup &amp; notebooks</text>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" fill="none" stroke="{INK}" stroke-opacity=".08"/>
</g>
</svg>
'''


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    stats = fetch(a.user)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    io.open(a.out, "w", encoding="utf-8", newline="\n").write(render(stats))
    print(f"wrote {a.out}: {stats['contributions']} contributions, {stats['repos']} repos, {stats['stars']} stars, "
          f"top languages: {', '.join(n for n, _ in stats['langs'][:5])}")
