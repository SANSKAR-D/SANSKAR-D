import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "SANSKAR-D")
TOKEN = os.environ["GITHUB_TOKEN"]
ASSETS_DIR = Path("assets")
ASSETS_DIR.mkdir(exist_ok=True)

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
    repositories(first: 10, orderBy: {field: PUSHED_AT, direction: DESC}, ownerAffiliations: OWNER) {
      nodes {
        name
        isPrivate
        defaultBranchRef {
          target {
            ... on Commit {
              history(first: 6) {
                nodes {
                  oid
                  messageHeadline
                  committedDate
                }
              }
            }
          }
        }
      }
    }
  }
}
"""

LEVEL_COLORS = {
    "NONE": "#21262d",
    "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32",
    "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}


def fetch_github_data() -> dict:
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-svg-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]["user"]


def extract_recent_commits(repos: list, limit: int = 6) -> list[tuple[str, str]]:
    commits = []
    for repo in repos:
        if repo.get("isPrivate"):
            continue
        branch = repo.get("defaultBranchRef")
        if not branch or not branch.get("target"):
            continue
        for c in branch["target"].get("history", {}).get("nodes", []):
            msg = c["messageHeadline"].strip()
            if "[skip ci]" in msg or msg.startswith("chore: update live profile SVGs"):
                continue
            commits.append((c["committedDate"], repo["name"], msg))

    commits.sort(key=lambda x: x[0], reverse=True)
    result = []
    for _, repo_name, msg in commits[:limit]:
        line = f"{repo_name}: {msg}"
        if len(line) > 35:
            line = line[:32] + "..."
        result.append((repo_name, line))

    while len(result) < limit:
        result.append(("git", "waiting for next commit..."))
    return result


def compute_streaks(weeks: list) -> tuple[int, int]:
    days = [day for w in weeks for day in w["contributionDays"]]
    best = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            best = max(best, run)
        else:
            run = 0

    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1

    return current, best


def render_room_banner(commits: list[tuple[str, str]]) -> str:
    def build_block(y_start: int) -> str:
        lines = [f'<text x="312" y="{y_start}" fill="#3fb950">$ git log --oneline</text>']
        for i, (_, text_line) in enumerate(commits, start=1):
            y = y_start + i * 16
            escaped = html.escape(text_line)
            lines.append(f'<text x="312" y="{y}" fill="#79c0ff">&gt; <tspan fill="#c9d1d9">{escaped}</tspan></text>')
        return "\n        ".join(lines)

    block_height = (len(commits) + 1) * 16
    log_markup = build_block(116) + "\n        " + build_block(116 + block_height)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 380" width="100%">
  <defs>
    <clipPath id="room-clip"><rect x="0" y="0" width="850" height="380" rx="18"/></clipPath>
    <clipPath id="window-clip"><rect x="44" y="46" width="166" height="122"/></clipPath>
    <clipPath id="screen-clip"><rect x="305" y="100" width="236" height="114"/></clipPath>
  </defs>
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .scroll-log {{ animation: scrollUp 14s linear infinite; }}
    @keyframes scrollUp {{
      0% {{ transform: translateY(0px); }}
      100% {{ transform: translateY(-{block_height}px); }}
    }}
    .cloud-1 {{ animation: drift 16s linear infinite; }}
    .cloud-2 {{ animation: drift 22s linear infinite; }}
    @keyframes drift {{
      0% {{ transform: translateX(-60px); }}
      100% {{ transform: translateX(220px); }}
    }}
    .blink {{ animation: blinkAnim 1s steps(2, start) infinite; }}
    @keyframes blinkAnim {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0; }} }}
    .zzz-1 {{ animation: floatZ 3s ease-in-out infinite; }}
    .zzz-2 {{ animation: floatZ 3s ease-in-out 1.2s infinite; }}
    @keyframes floatZ {{
      0% {{ transform: translate(0, 0); opacity: 0; }}
      30% {{ opacity: 0.85; }}
      100% {{ transform: translate(8px, -18px); opacity: 0; }}
    }}
    .steam {{ animation: steamUp 2.6s ease-in-out infinite; }}
    @keyframes steamUp {{
      0% {{ transform: translateY(0); opacity: 0.7; }}
      100% {{ transform: translateY(-10px); opacity: 0; }}
    }}
    .clock-sec {{ transform-origin: 730px 66px; animation: tick 12s linear infinite; }}
    @keyframes tick {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
  </style>

  <g clip-path="url(#room-clip)">
    <rect width="850" height="295" fill="#181c28"/>
    <rect y="295" width="850" height="85" fill="#2d2621"/>
    <rect y="295" width="850" height="6" fill="#3d332c"/>
    <rect y="338" width="850" height="3" fill="#241e1a"/>

    <rect x="36" y="38" width="182" height="138" fill="#10131c"/>
    <g clip-path="url(#window-clip)">
      <rect x="44" y="46" width="166" height="122" fill="#85b4e8"/>
      <rect x="44" y="128" width="166" height="40" fill="#a8ccf0"/>
      <g class="cloud-1" fill="#ffffff" opacity="0.9">
        <rect x="10" y="66" width="36" height="10"/><rect x="18" y="58" width="20" height="8"/>
      </g>
      <g class="cloud-2" fill="#ffffff" opacity="0.75">
        <rect x="50" y="102" width="44" height="10"/><rect x="60" y="94" width="24" height="8"/>
      </g>
    </g>
    <rect x="124" y="46" width="6" height="122" fill="#10131c"/>
    <rect x="44" y="104" width="166" height="6" fill="#10131c"/>
    <rect x="30" y="176" width="194" height="10" fill="#4f3728"/>

    <rect x="242" y="34" width="320" height="46" fill="#0d1117" stroke="#30363d" stroke-width="3"/>
    <rect x="248" y="40" width="308" height="34" fill="#f3ebd8"/>
    <text x="402" y="65" text-anchor="middle" class="mono" font-size="24" font-weight="800" fill="#181c28" letter-spacing="3">SANSKAR GUPTA</text>

    <circle cx="730" cy="66" r="26" fill="#0d1117"/>
    <circle cx="730" cy="66" r="21" fill="#f3ebd8"/>
    <line x1="730" y1="66" x2="721" y2="57" stroke="#181c28" stroke-width="3" stroke-linecap="square"/>
    <line class="clock-sec" x1="730" y1="66" x2="730" y2="50" stroke="#e05d44" stroke-width="2" stroke-linecap="square"/>
    <circle cx="730" cy="66" r="3" fill="#181c28"/>

    <rect x="632" y="156" width="168" height="10" fill="#6b442a"/>
    <rect x="632" y="166" width="168" height="4" fill="#4a2e1c"/>
    <rect x="646" y="122" width="14" height="34" fill="#3b82f6"/>
    <rect x="662" y="114" width="16" height="42" fill="#58a6ff"/>
    <rect x="680" y="126" width="14" height="30" fill="#3fb950"/>
    <rect x="696" y="118" width="16" height="38" fill="#facc15"/>
    <rect x="714" y="124" width="12" height="32" fill="#f97316"/>
    <rect x="728" y="116" width="14" height="40" fill="#a855f7"/>
    <rect x="744" y="128" width="14" height="28" fill="#ec4899"/>

    <rect x="295" y="92" width="256" height="130" rx="4" fill="#2c3344"/>
    <rect x="303" y="98" width="240" height="118" fill="#0d1117"/>
    <rect x="408" y="222" width="30" height="22" fill="#2c3344"/>
    <rect x="384" y="242" width="78" height="8" fill="#1f2430"/>

    <g clip-path="url(#screen-clip)">
      <g class="scroll-log mono" font-size="10.2">
        {log_markup}
      </g>
      <rect class="blink" x="528" y="198" width="7" height="11" fill="#3fb950"/>
    </g>

    <rect x="236" y="250" width="374" height="14" fill="#754c2e"/>
    <rect x="236" y="264" width="374" height="5" fill="#52331d"/>
    <rect x="256" y="269" width="16" height="54" fill="#52331d"/>
    <rect x="574" y="269" width="16" height="54" fill="#52331d"/>

    <rect x="530" y="224" width="22" height="26" fill="#e6edf3"/>
    <rect x="552" y="230" width="7" height="12" fill="none" stroke="#e6edf3" stroke-width="3"/>
    <g class="steam" fill="#8b949e">
      <rect x="535" y="214" width="3" height="6"/><rect x="543" y="210" width="3" height="8"/>
    </g>

    <rect x="116" y="280" width="46" height="44" fill="#b4532a"/>
    <rect x="110" y="272" width="58" height="10" fill="#c96236"/>
    <rect x="135" y="224" width="8" height="48" fill="#22c55e"/>
    <rect x="112" y="236" width="24" height="10" fill="#4ade80"/>
    <rect x="142" y="246" width="26" height="10" fill="#4ade80"/>
    <rect x="118" y="254" width="18" height="8" fill="#22c55e"/>
    <rect x="142" y="230" width="18" height="8" fill="#22c55e"/>

    <g>
      <rect x="648" y="302" width="56" height="22" fill="#f59e0b"/>
      <rect x="696" y="294" width="22" height="26" fill="#f59e0b"/>
      <rect x="696" y="286" width="6" height="8" fill="#f59e0b"/>
      <rect x="712" y="286" width="6" height="8" fill="#f59e0b"/>
      <rect x="634" y="314" width="16" height="8" fill="#d97706"/>
      <rect x="702" y="304" width="5" height="3" fill="#181c28"/>
      <rect x="711" y="304" width="5" height="3" fill="#181c28"/>
      <text x="726" y="286" class="mono zzz-1" font-size="14" font-weight="700" fill="#8b949e">z</text>
      <text x="740" y="272" class="mono zzz-2" font-size="18" font-weight="700" fill="#8b949e">Z</text>
    </g>
  </g>
</svg>
"""


def render_activity_card(calendar: dict) -> str:
    weeks = calendar["weeks"]
    total = calendar["totalContributions"]
    current_streak, best_streak = compute_streaks(weeks)

    recent_weeks = weeks[-24:]
    cells = []
    for col, week in enumerate(recent_weeks):
        for row, day in enumerate(week["contributionDays"]):
            x = col * 18
            y = row * 18
            level = day["contributionLevel"]
            color = LEVEL_COLORS.get(level, "#21262d")
            cls = ""
            if level == "FOURTH_QUARTILE":
                cls = ' class="c1"'
            elif level == "THIRD_QUARTILE":
                cls = ' class="c2"'
            cells.append(f'<rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{color}"{cls}/>')

    grid_markup = "\n    ".join(cells)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 212" width="100%">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
    .c1 {{ animation: twinkle 2.6s ease-in-out infinite; }}
    .c2 {{ animation: twinkle 3.4s ease-in-out 0.8s infinite; }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
  </style>

  <rect x="1" y="1" width="848" height="210" rx="16" fill="#161b22" stroke="#30363d" stroke-width="1.5"/>
  <text x="32" y="38" class="mono" font-size="13" font-weight="700" fill="#3fb950" letter-spacing="1.5">&gt; ACTIVITY</text>

  <!-- Live 24-Week GitHub Heatmap -->
  <g transform="translate(32, 56)">
    {grid_markup}
  </g>

  <!-- Live Streaks & Yearly Contributions -->
  <g transform="translate(500, 62)">
    <text x="0" y="12" class="mono" font-size="11" fill="#8b949e" letter-spacing="1">CURRENT STREAK</text>
    <text x="0" y="34" class="sans" font-size="18" font-weight="700" fill="#f0f6fc">{current_streak} days</text>

    <text x="0" y="64" class="mono" font-size="11" fill="#8b949e" letter-spacing="1">BEST STREAK</text>
    <text x="0" y="86" class="sans" font-size="18" font-weight="700" fill="#f0f6fc">{best_streak} days</text>

    <text x="0" y="116" class="mono" font-size="11" fill="#8b949e" letter-spacing="1">THIS YEAR</text>
    <text x="0" y="138" class="sans" font-size="18" font-weight="700" fill="#3fb950">{total}</text>
  </g>

  <!-- Competitive Programming Column -->
  <g transform="translate(675, 62)">
    <text x="0" y="12" class="mono" font-size="11" fill="#8b949e" letter-spacing="1">CODEFORCES</text>
    <text x="0" y="34" class="sans" font-size="16" font-weight="700" fill="#03a89e">Specialist</text>

    <text x="0" y="64" class="mono" font-size="11" fill="#8b949e" letter-spacing="1">LEETCODE</text>
    <text x="0" y="86" class="sans" font-size="16" font-weight="700" fill="#facc15">Knight (700+)</text>

    <text x="0" y="116" class="mono" font-size="11" fill="#8b949e" letter-spacing="1">CODECHEF</text>
    <text x="0" y="138" class="sans" font-size="16" font-weight="700" fill="#3fb950">2★ (1500+)</text>
  </g>
</svg>
"""


def main():
    user = fetch_github_data()
    commits = extract_recent_commits(user["repositories"]["nodes"], limit=6)
    calendar = user["contributionsCollection"]["contributionCalendar"]

    (ASSETS_DIR / "room-banner.svg").write_text(render_room_banner(commits), encoding="utf-8")
    (ASSETS_DIR / "activity-cp-card.svg").write_text(render_activity_card(calendar), encoding="utf-8")
    print("Updated assets/room-banner.svg and assets/activity-cp-card.svg")


if __name__ == "__main__":
    main()
