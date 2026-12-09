"""Generates assets/stats.svg (GitHub stats + top languages) for the profile README.
Runs inside GitHub Actions (see .github/workflows/stats.yml). No third-party services needed."""
import json, os, urllib.request, urllib.parse
from html import escape

USER = os.environ.get("GH_USER", "umang1886")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
F = "'Segoe UI',-apple-system,Helvetica,Arial,sans-serif"
M = "'SFMono-Regular',Consolas,'Courier New',monospace"
LANG_COLORS = {"Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "JavaScript": "#f1e05a", "TypeScript": "#3178c6",
               "HTML": "#e34c26", "CSS": "#663399", "Java": "#b07219", "C": "#7e7e7e", "C++": "#f34b7d",
               "Shell": "#89e051", "SQL": "#e38c00", "PLpgSQL": "#336790", "TSQL": "#e38c00"}

def api(path, data=None):
    req = urllib.request.Request("https://api.github.com" + path, data=data)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-stats")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def fetch():
    user = api(f"/users/{USER}")
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    stars = sum(r["stargazers_count"] for r in repos)
    langs = {}
    for r in repos:
        if r.get("fork"):
            continue
        try:
            for k, v in api(f"/repos/{USER}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception:
            pass
    def count(q):
        try:
            return api("/search/issues?q=" + urllib.parse.quote(q) + "&per_page=1")["total_count"]
        except Exception:
            return 0
    try:
        commits = api(f"/search/commits?q=author:{USER}&per_page=1")["total_count"]
    except Exception:
        commits = 0
    return dict(repos=user["public_repos"], followers=user["followers"], following=user["following"], stars=stars,
                commits=commits, prs=count(f"author:{USER} type:pr"), issues=count(f"author:{USER} type:issue"), langs=langs)

def build(d):
    rows = [("Public Repos", d["repos"], "#58a6ff"), ("Total Stars", d["stars"], "#e3b341"),
            ("Total Commits", d["commits"], "#3fb950"), ("Pull Requests", d["prs"], "#bc8cff"),
            ("Issues", d["issues"], "#f78166"), ("Followers", d["followers"], "#39c5cf")]
    stat = ""
    for i, (k, v, c) in enumerate(rows):
        y = 92 + i * 27
        stat += (f'<circle cx="44" cy="{y-5}" r="5" fill="{c}"/>'
                 f'<text x="60" y="{y}" font-family="{F}" font-size="14" fill="#c9d1d9">{k}</text>'
                 f'<text x="405" y="{y}" text-anchor="end" font-family="{M}" font-size="15" font-weight="700" fill="#ffffff">{v}</text>')
    total = sum(d["langs"].values()) or 1
    top = sorted(d["langs"].items(), key=lambda x: -x[1])[:5]
    lang = ""
    for i, (k, v) in enumerate(top):
        y = 86 + i * 31
        pct = v / total * 100
        w = max(4, 330 * pct / 100)
        col = LANG_COLORS.get(k, "#8b949e")
        lang += (f'<text x="485" y="{y}" font-family="{F}" font-size="13" fill="#c9d1d9">{escape(k)}</text>'
                 f'<text x="845" y="{y}" text-anchor="end" font-family="{M}" font-size="12" fill="#8b949e">{pct:.1f}%</text>'
                 f'<rect x="485" y="{y+7}" width="360" height="8" rx="4" fill="#21262d"/>'
                 f'<rect class="bar" x="485" y="{y+7}" width="{w*360/330:.0f}" height="8" rx="4" fill="{col}" style="animation-delay:{i*0.15:.2f}s"/>')
    if not top:
        lang = f'<text x="485" y="100" font-family="{F}" font-size="13" fill="#8b949e">No language data yet</text>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260">
<defs><linearGradient id="bd" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3fb950"/><stop offset="1" stop-color="#58a6ff"/></linearGradient></defs>
<style>.bar{{transform-box:fill-box;transform-origin:left;animation:g 1.2s ease-out both}}@keyframes g{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}</style>
<rect x="1.5" y="1.5" width="429" height="257" rx="14" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
<rect x="468.5" y="1.5" width="430" height="257" rx="14" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
<rect x="30" y="30" width="5" height="22" rx="2.5" fill="url(#bd)"/>
<text x="46" y="48" font-family="{F}" font-size="18" font-weight="700" fill="#ffffff">GitHub Stats</text>
<text x="415" y="47" text-anchor="end" font-family="{M}" font-size="11" fill="#6e7681">@{USER}</text>
{stat}
<rect x="485" y="30" width="5" height="22" rx="2.5" fill="url(#bd)"/>
<text x="501" y="48" font-family="{F}" font-size="18" font-weight="700" fill="#ffffff">Top Languages</text>
{lang}
</svg>'''

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    open("assets/stats.svg", "w", encoding="utf-8").write(build(fetch()))
    print("stats.svg updated")
