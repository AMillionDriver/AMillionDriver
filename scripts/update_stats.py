import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "AMillionDriver")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar { totalContributions }
    }
  }
}
"""

req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8"),
    headers={
        "Authorization": f"bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "AMillionDriver-Profile-Stats-Bot",
    },
)
with urllib.request.urlopen(req, timeout=20) as resp:
    payload = json.loads(resp.read().decode("utf-8"))

if "errors" in payload:
    raise SystemExit(f"GraphQL error: {payload['errors']}")

data = payload["data"]["user"]
repos = data["repositories"]["totalCount"]
stars = sum(r["stargazerCount"] for r in data["repositories"]["nodes"])
commits = data["contributionsCollection"]["totalCommitContributions"]
prs = data["contributionsCollection"]["totalPullRequestContributions"]
issues = data["contributionsCollection"]["totalIssueContributions"]
contribs = data["contributionsCollection"]["contributionCalendar"]["totalContributions"]

lang_totals = {}
for r in data["repositories"]["nodes"]:
    for edge in r["languages"]["edges"]:
        name = edge["node"]["name"]
        lang_totals[name] = lang_totals.get(name, 0) + edge["size"]

top_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
top_sum = sum(v for _, v in top_langs) or 1

PALETTE = ["#f4a7b9", "#d8b4e2", "#f6c1a8", "#f7c8d4", "#c8b6e2", "#e89eb8"]
out_dir = Path("assets")
out_dir.mkdir(parents=True, exist_ok=True)

stats_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="170" viewBox="0 0 420 170" fill="none">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="420" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#221d2d"/>
      <stop offset="100%" stop-color="#1a1724"/>
    </linearGradient>
    <linearGradient id="border" x1="0" y1="0" x2="420" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f4a7b9" stop-opacity="0.55"/>
      <stop offset="50%" stop-color="#d8b4e2" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#f6c1a8" stop-opacity="0.45"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="220" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f7c8d4"/>
      <stop offset="100%" stop-color="#d8b4e2"/>
    </linearGradient>
  </defs>
  <rect x="0.75" y="0.75" width="418.5" height="168.5" rx="12" fill="url(#bg)" stroke="url(#border)" stroke-width="1.2"/>
  <circle cx="386" cy="24" r="3" fill="#f7c8d4" opacity="0.55"/>
  <circle cx="370" cy="36" r="1.8" fill="#f6c1a8" opacity="0.45"/>
  <text x="24" y="34" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="14" font-weight="600" fill="url(#titleGrad)">{USERNAME} // Stats</text>
  <line x1="24" y1="46" x2="396" y2="46" stroke="#f4a7b9" stroke-opacity="0.18" stroke-width="1"/>

  <g font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="12.5">
    <text x="24" y="72" fill="#cbbcd1">Total Stars</text>
    <text x="190" y="72" fill="#f7c8d4" font-weight="600" text-anchor="end">{stars}</text>

    <text x="24" y="96" fill="#cbbcd1">Commits (1y)</text>
    <text x="190" y="96" fill="#f4a7b9" font-weight="600" text-anchor="end">{commits}</text>

    <text x="24" y="120" fill="#cbbcd1">Pull Requests</text>
    <text x="190" y="120" fill="#d8b4e2" font-weight="600" text-anchor="end">{prs}</text>

    <text x="24" y="144" fill="#cbbcd1">Issues</text>
    <text x="190" y="144" fill="#f6c1a8" font-weight="600" text-anchor="end">{issues}</text>
  </g>

  <line x1="210" y1="58" x2="210" y2="148" stroke="#d8b4e2" stroke-opacity="0.16" stroke-width="1"/>

  <g font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" text-anchor="middle">
    <text x="310" y="98" font-size="30" font-weight="700" fill="#f7c8d4">{contribs}</text>
    <text x="310" y="117" font-size="11" fill="#cbbcd1" letter-spacing="0.6">CONTRIBUTIONS</text>
    <rect x="266" y="128" width="88" height="20" rx="10" fill="#f4a7b9" fill-opacity="0.14" stroke="#f4a7b9" stroke-opacity="0.35" stroke-width="1"/>
    <text x="310" y="142" font-size="10.5" font-weight="600" fill="#f4a7b9">{repos} Repos</text>
  </g>
</svg>
'''

bar_x, bar_y, bar_w, bar_h = 24, 62, 372, 10
segments = []
cur_x = bar_x
for i, (name, val) in enumerate(top_langs):
    w = (val / top_sum) * bar_w
    color = PALETTE[i % len(PALETTE)]
    segments.append(f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{w + 0.5:.2f}" height="{bar_h}" fill="{color}"/>')
    cur_x += w

legend_items = []
for i, (name, val) in enumerate(top_langs):
    pct = val / top_sum * 100
    col = i % 2
    row = i // 2
    lx = 24 + col * 195
    ly = 96 + row * 24
    color = PALETTE[i % len(PALETTE)]
    legend_items.append(
        f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
        f'<text x="{lx + 16}" y="{ly}" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="12" fill="#eadbe4">{name}</text>'
        f'<text x="{lx + 168}" y="{ly}" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="11.5" fill="#cbbcd1" text-anchor="end">{pct:.1f}%</text>'
    )

langs_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="420" height="170" viewBox="0 0 420 170" fill="none">
  <defs>
    <linearGradient id="bg2" x1="0" y1="0" x2="420" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#221d2d"/>
      <stop offset="100%" stop-color="#1a1724"/>
    </linearGradient>
    <linearGradient id="border2" x1="0" y1="0" x2="420" y2="170" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#d8b4e2" stop-opacity="0.5"/>
      <stop offset="50%" stop-color="#f4a7b9" stop-opacity="0.4"/>
      <stop offset="100%" stop-color="#f6c1a8" stop-opacity="0.5"/>
    </linearGradient>
    <linearGradient id="titleGrad2" x1="0" y1="0" x2="220" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f6c1a8"/>
      <stop offset="100%" stop-color="#f4a7b9"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.75" y="0.75" width="418.5" height="168.5" rx="12" fill="url(#bg2)" stroke="url(#border2)" stroke-width="1.2"/>
  <text x="24" y="34" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="14" font-weight="600" fill="url(#titleGrad2)">Top Languages</text>
  <line x1="24" y1="46" x2="396" y2="46" stroke="#d8b4e2" stroke-opacity="0.18" stroke-width="1"/>
  <g clip-path="url(#barClip)">
    {"".join(segments)}
  </g>
  {"".join(legend_items)}
</svg>
'''

(out_dir / "github_stats.svg").write_text(stats_svg, encoding="utf-8")
(out_dir / "top_langs.svg").write_text(langs_svg, encoding="utf-8")
print(f"Updated SVGs: repos={repos}, stars={stars}, commits={commits}, prs={prs}, issues={issues}, contribs={contribs}")
