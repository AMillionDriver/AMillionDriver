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
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            color
            weekday
            date
          }
        }
      }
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

# ---- Sakura Branch-Framed Contribution Calendar + Eating/Barfing Snake SVG ----
weeks = data["contributionsCollection"]["contributionCalendar"]["weeks"]
# Keep last 52 weeks cleanly centered
weeks = weeks[-52:]
num_weeks = len(weeks)

# Pink + Cream palette
DAY_COLORS = [
    "#2e2534",  # 0: subtle dusk plum
    "#805468",  # 1: dusty rose
    "#d48da4",  # 2: soft blush
    "#f4a7b9",  # 3: sakura pink
    "#f9e5cd",  # 4: warm cream highlight
]

def level_for_count(c):
    if c <= 0:
        return 0
    if c <= 2:
        return 1
    if c <= 5:
        return 2
    if c <= 10:
        return 3
    return 4

CELL = 11
GAP = 3
STEP = CELL + GAP
GRID_X = 36
GRID_Y = 48
GRID_W = num_weeks * STEP - GAP
GRID_H = 7 * STEP - GAP
CW = GRID_X * 2 + GRID_W
CH = GRID_Y + GRID_H + 54

# Build a continuous, non-skipping serpentine path across ALL 7 rows (0..6)
# over the exact active columns containing lit contribution cells
lit_coords = set()
for w_idx, w in enumerate(weeks):
    for d in w["contributionDays"]:
        if d["contributionCount"] > 0:
            lit_coords.add((w_idx, d["weekday"]))

if lit_coords:
    min_c = min(c for c, _ in lit_coords)
    max_c = max(c for c, _ in lit_coords)
else:
    min_c, max_c = 0, num_weeks - 1

snake_path = []
for r in range(7):
    cols = range(min_c, max_c + 1) if r % 2 == 0 else range(max_c, min_c - 1, -1)
    for c in cols:
        snake_path.append((c, r))

# Calm, smooth watchable pacing (28s total loop)
TOTAL_DUR = 28.0
EAT_END = 22.8
BARF_START = 23.0
BARF_END = 26.2

# Map EVERY (col, row) -> exact time the snake head arrives over it
eat_time_map = {}
n_pts = len(snake_path)
for i, coord in enumerate(snake_path):
    eat_time_map[coord] = (i / max(1, n_pts - 1)) * EAT_END

cells_svg = []
for w_idx, w in enumerate(weeks):
    for d in w["contributionDays"]:
        r_idx = d["weekday"]
        cnt = d["contributionCount"]
        lvl = level_for_count(cnt)
        fill = DAY_COLORS[lvl]
        x = GRID_X + w_idx * STEP
        y = GRID_Y + r_idx * STEP
        if (w_idx, r_idx) in eat_time_map and lvl > 0:
            te = eat_time_map[(w_idx, r_idx)]
            t1 = max(0.001, (te - 0.04) / TOTAL_DUR)
            t2 = min(0.92, (te + 0.06) / TOTAL_DUR)
            # Regurgitate cells smoothly back during the barf wave
            t3 = min(0.95, (BARF_START + 1.0) / TOTAL_DUR)
            t4 = min(0.97, (BARF_END - 0.2) / TOTAL_DUR)
            cells_svg.append(
                f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}">'
                f'<animate attributeName="fill" values="{fill};{fill};#2e2534;#2e2534;{fill};{fill}" '
                f'keyTimes="0;{t1:.4f};{t2:.4f};{t3:.4f};{t4:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>'
                f'</rect>'
            )
        else:
            cells_svg.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{fill}"/>')

# Build smooth motion keyTimes for snake head + 3 trailing body segments
def build_motion_vals(seg_offset_idx):
    xs, ys, kts = [], [], []
    last_c, last_r = snake_path[-1]
    prev_c, prev_r = snake_path[max(0, n_pts - 1 - seg_offset_idx)]
    for i in range(n_pts):
        idx = max(0, i - seg_offset_idx)
        c, r = snake_path[idx]
        xs.append(f"{GRID_X + c * STEP + CELL / 2:.1f}")
        ys.append(f"{GRID_Y + r * STEP + CELL / 2:.1f}")
        t = (i / max(1, n_pts - 1)) * (EAT_END / TOTAL_DUR)
        kts.append(f"{t:.4f}")
    # Hold tail cleanly during barf pause
    lx = f"{GRID_X + prev_c * STEP + CELL / 2:.1f}"
    ly = f"{GRID_Y + prev_r * STEP + CELL / 2:.1f}"
    sx = f"{GRID_X + snake_path[0][0] * STEP + CELL / 2:.1f}"
    sy = f"{GRID_Y + snake_path[0][1] * STEP + CELL / 2:.1f}"
    xs.extend([lx, lx, sx])
    ys.extend([ly, ly, sy])
    kts.extend([f"{BARF_END / TOTAL_DUR:.4f}", "0.9600", "1.0000"])
    return ";".join(xs), ";".join(ys), ";".join(kts)

head_x, head_y, head_kt = build_motion_vals(0)
b1_x, b1_y, b1_kt = build_motion_vals(1)
b2_x, b2_y, b2_kt = build_motion_vals(2)
b3_x, b3_y, b3_kt = build_motion_vals(3)

# Barf coordinates originate from snake head's end position (bottom-right corner)
bx0 = GRID_X + snake_path[-1][0] * STEP + CELL / 2
by0 = GRID_Y + snake_path[-1][1] * STEP + CELL / 2
t_bs = BARF_START / TOTAL_DUR
t_bm = (BARF_START + 0.9) / TOTAL_DUR
t_be = BARF_END / TOTAL_DUR

barf_particles = [
    (-28, -26, "#f4a7b9", 6),
    (-46, -12, "#f9e5cd", 5),
    (-16, -34, "#d8b4e2", 5.5),
    (-38, 10, "#f7c8d4", 6),
    (-62, -4, "#f4a7b9", 4.5),
    (-24, 18, "#f9e5cd", 5),
    (-52, 16, "#e89eb8", 5),
    (-10, -22, "#f6c1a8", 4.5),
]
barf_svg = []
for ox, oy, col, sz in barf_particles:
    barf_svg.append(
        f'<rect x="{bx0 - sz/2:.1f}" y="{by0 - sz/2:.1f}" width="{sz}" height="{sz}" rx="1.5" fill="{col}" opacity="0">'
        f'<animate attributeName="opacity" values="0;0;1;0.9;0;0" '
        f'keyTimes="0;{t_bs:.4f};{t_bs + 0.015:.4f};{t_bm:.4f};{t_be:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>'
        f'<animate attributeName="x" values="{bx0 - sz/2:.1f};{bx0 - sz/2:.1f};{bx0 + ox*0.6 - sz/2:.1f};{bx0 + ox - sz/2:.1f};{bx0 + ox - sz/2:.1f};{bx0 - sz/2:.1f}" '
        f'keyTimes="0;{t_bs:.4f};{t_bs + 0.04:.4f};{t_bm:.4f};{t_be:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>'
        f'<animate attributeName="y" values="{by0 - sz/2:.1f};{by0 - sz/2:.1f};{by0 + oy*0.8 - sz/2:.1f};{by0 + oy + 8 - sz/2:.1f};{by0 + oy + 8 - sz/2:.1f};{by0 - sz/2:.1f}" '
        f'keyTimes="0;{t_bs:.4f};{t_bs + 0.04:.4f};{t_bm:.4f};{t_be:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>'
        f'</rect>'
    )

# Tiny "BLEH!" puff ellipse right at snake mouth during barf
barf_stream = (
    f'<ellipse cx="{bx0 - 12:.1f}" cy="{by0:.1f}" rx="14" ry="5" fill="#f9e5cd" opacity="0">'
    f'<animate attributeName="opacity" values="0;0;0.85;0.6;0;0" '
    f'keyTimes="0;{t_bs:.4f};{t_bs + 0.015:.4f};{t_bm:.4f};{t_be:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>'
    f'<animate attributeName="rx" values="2;2;18;24;2;2" '
    f'keyTimes="0;{t_bs:.4f};{t_bs + 0.03:.4f};{t_bm:.4f};{t_be:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>'
    f'</ellipse>'
)

# Legend swatches (pink -> cream)
legend_x = CW - 148
legend_y = CH - 24
legend_swatches = "".join(
    f'<rect x="{legend_x + 34 + i * 15}" y="{legend_y - 9}" width="10" height="10" rx="2" fill="{DAY_COLORS[i]}"/>'
    for i in range(5)
)

contrib_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{CW}" height="{CH}" viewBox="0 0 {CW} {CH}" fill="none">
  <defs>
    <linearGradient id="cbg" x1="0" y1="0" x2="{CW}" y2="{CH}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#241c2b"/>
      <stop offset="60%" stop-color="#1e1825"/>
      <stop offset="100%" stop-color="#291f2a"/>
    </linearGradient>
    <linearGradient id="woodGrad" x1="0" y1="0" x2="{CW}" y2="{CH}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#5d4043"/>
      <stop offset="50%" stop-color="#4a3337"/>
      <stop offset="100%" stop-color="#614245"/>
    </linearGradient>
    <linearGradient id="titlePinkCream" x1="0" y1="0" x2="260" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f4a7b9"/>
      <stop offset="100%" stop-color="#f9e5cd"/>
    </linearGradient>
  </defs>

  <!-- Base card -->
  <rect x="4" y="4" width="{CW - 8}" height="{CH - 8}" rx="16" fill="url(#cbg)" stroke="#f4a7b9" stroke-opacity="0.28" stroke-width="1"/>

  <!-- Twisting tree branches & roots framing the edges -->
  <g stroke="url(#woodGrad)" stroke-linecap="round" stroke-linejoin="round" fill="none">
    <!-- Top branch -->
    <path d="M10 38 C28 10, 95 14, 180 10 C270 6, 360 16, 480 11 C610 6, 700 16, {CW - 14} 18" stroke-width="7"/>
    <path d="M110 11 C135 22, 160 20, 178 27" stroke-width="3"/>
    <path d="M310 11 C330 21, 355 23, 376 19" stroke-width="2.5"/>
    <path d="M{CW - 160} 13 C{CW - 125} 26, {CW - 95} 22, {CW - 70} 30" stroke-width="3"/>
    <!-- Left root/trunk edge -->
    <path d="M14 26 C6 70, 22 105, 11 146 C6 168, 12 184, 18 {CH - 16}" stroke-width="8"/>
    <path d="M14 96 C26 108, 28 122, 24 134" stroke-width="2.8"/>
    <!-- Right branch/root edge -->
    <path d="M{CW - 14} 18 C{CW - 6} 62, {CW - 22} 108, {CW - 11} 152 C{CW - 6} 174, {CW - 14} 186, {CW - 18} {CH - 16}" stroke-width="7.5"/>
    <path d="M{CW - 14} 122 C{CW - 28} 132, {CW - 28} 148, {CW - 24} 158" stroke-width="2.6"/>
    <!-- Bottom tangled roots -->
    <path d="M18 {CH - 16} C90 {CH - 6}, 170 {CH - 18}, 290 {CH - 10} C410 {CH - 3}, 560 {CH - 18}, 690 {CH - 10} C740 {CH - 7}, {CW - 60} {CH - 16}, {CW - 18} {CH - 16}" stroke-width="7.5"/>
    <path d="M180 {CH - 13} C198 {CH - 24}, 220 {CH - 22}, 235 {CH - 28}" stroke-width="2.5"/>
    <path d="M{CW - 200} {CH - 12} C{CW - 180} {CH - 23}, {CW - 155} {CH - 22}, {CW - 140} {CH - 28}" stroke-width="2.6"/>
  </g>

  <!-- Subtle bark highlight lines -->
  <g stroke="#856062" stroke-opacity="0.45" stroke-width="1.2" stroke-linecap="round" fill="none">
    <path d="M35 16 C110 12, 160 12, 230 10"/>
    <path d="M16 {CH - 20} C110 {CH - 10}, 180 {CH - 18}, 250 {CH - 13}"/>
    <path d="M{CW - 16} 44 C{CW - 12} 76, {CW - 20} 102, {CW - 16} 130"/>
  </g>

  <!-- Tiny sakura blossoms & cream buds on the branch corners -->
  <g>
    <circle cx="26" cy="22" r="5" fill="#f4a7b9"/>
    <circle cx="34" cy="18" r="3.8" fill="#f9e5cd"/>
    <circle cx="18" cy="30" r="3.6" fill="#f7c8d4"/>
    <circle cx="178" cy="27" r="3.5" fill="#f4a7b9"/>
    <circle cx="{CW - 26}" cy="24" r="5" fill="#f7c8d4"/>
    <circle cx="{CW - 34}" cy="19" r="3.6" fill="#f9e5cd"/>
    <circle cx="{CW - 68}" cy="31" r="3.4" fill="#f4a7b9"/>
    <circle cx="28" cy="{CH - 22}" r="4.5" fill="#f9e5cd"/>
    <circle cx="36" cy="{CH - 16}" r="3.5" fill="#f4a7b9"/>
    <circle cx="{CW - 26}" cy="{CH - 20}" r="4.5" fill="#f4a7b9"/>
    <circle cx="{CW - 35}" cy="{CH - 25}" r="3.5" fill="#f9e5cd"/>
    <circle cx="236" cy="{CH - 28}" r="3" fill="#f7c8d4"/>
  </g>

  <!-- Header -->
  <text x="{GRID_X}" y="36" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="12.5" font-weight="600" fill="url(#titlePinkCream)">Sakura Contributions · {contribs} in the last year</text>

  <!-- Contribution grid -->
  {"".join(cells_svg)}

  <!-- Barf splash stream & chunks -->
  {barf_stream}
  {"".join(barf_svg)}

  <!-- Cute 4-segment Pink/Cream Snake -->
  <circle r="4.2" fill="#d8b4e2" opacity="0.9">
    <animate attributeName="cx" values="{b3_x}" keyTimes="{b3_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{b3_y}" keyTimes="{b3_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
  </circle>
  <circle r="4.8" fill="#e89eb8" opacity="0.95">
    <animate attributeName="cx" values="{b2_x}" keyTimes="{b2_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{b2_y}" keyTimes="{b2_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
  </circle>
  <circle r="5.4" fill="#f4a7b9">
    <animate attributeName="cx" values="{b1_x}" keyTimes="{b1_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{b1_y}" keyTimes="{b1_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
  </circle>
  <!-- Head with slight puff during barf -->
  <circle r="6.3" fill="#f9e5cd" stroke="#f4a7b9" stroke-width="1.3">
    <animate attributeName="cx" values="{head_x}" keyTimes="{head_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{head_y}" keyTimes="{head_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
    <animate attributeName="r" values="6.3;6.3;7.8;6.3;6.3" keyTimes="0;{t_bs:.4f};{t_bs + 0.025:.4f};{t_be:.4f};1" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
  </circle>
  <!-- Tiny cute eye -->
  <circle r="1.4" fill="#2a2233">
    <animate attributeName="cx" values="{head_x}" keyTimes="{head_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
    <animate attributeName="cy" values="{';'.join(f'{float(v)-1.6:.1f}' for v in head_y.split(';'))}" keyTimes="{head_kt}" dur="{TOTAL_DUR}s" repeatCount="indefinite"/>
  </circle>

  <!-- Footer legend -->
  <text x="{GRID_X}" y="{legend_y}" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="10.5" fill="#cbbcd1">eat · barf · repeat 🌸</text>
  <text x="{legend_x}" y="{legend_y}" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="10.5" fill="#cbbcd1">Less</text>
  {legend_swatches}
  <text x="{legend_x + 34 + 5 * 15 + 4}" y="{legend_y}" font-family="Segoe UI, -apple-system, BlinkMacSystemFont, sans-serif" font-size="10.5" fill="#cbbcd1">More</text>
</svg>
'''
(out_dir / "sakura_contrib_snake.svg").write_text(contrib_svg, encoding="utf-8")
print(f"Updated SVGs: repos={repos}, stars={stars}, commits={commits}, prs={prs}, issues={issues}, contribs={contribs}")
