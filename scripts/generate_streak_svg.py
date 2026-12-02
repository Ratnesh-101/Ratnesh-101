#!/usr/bin/env python3
"""Generate an animated GitHub-streak SVG (squares light up one by one).
Works standalone; designed to run in a GitHub Action daily to stay live.
Usage: python generate_streak_svg.py [username] [output.svg]
Writes output-dark.svg and output-light.svg.
"""
import sys, json, os, datetime, urllib.request

USER = sys.argv[1] if len(sys.argv) > 1 else "Ratnesh-101"
OUT  = sys.argv[2] if len(sys.argv) > 2 else "contrib-heatmap.svg"

def get_data(user):
    # prefer the snapshot fetch_contributions.py just scraped from github itself,
    # so this graph and the stats card always agree on the numbers
    snap = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "contributions.json")
    if os.path.exists(snap):
        with open(snap, "r", encoding="utf-8") as f:
            d = json.load(f)
        if d.get("username", "").lower() == user.lower() and all("level" in x for x in d["days"]):
            return {"contributions": d["days"], "total": {"lastYear": d["total_contributions"]}}
    url = f"https://github-contributions-api.jogruber.de/v4/{user}?y=last"
    try:
        with urllib.request.urlopen(url, timeout=25) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        # fallback to local contributions.json if available
        if os.path.exists(snap):
            with open(snap, "r", encoding="utf-8") as f:
                d = json.load(f)
            return {"contributions": d["days"], "total": {"lastYear": d["total_contributions"]}}
        raise

data = get_data(USER)
contribs = data["contributions"]
total = data["total"]["lastYear"]

# ---- layout matching AVIVASHISHTA29 ----
CELL, GAP, RAD, LEFT, TOP = 13, 3, 2.5, 34, 24
# theme: (levels, label color, total color, flash brightness)
THEMES = {
    "dark": (["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"], "#7d8590", "#e6edf3", 2.8),
    "light": (["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"], "#59636e", "#1f2328", 0.8),  # <1 darkens, so the flash shows on white
}
MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]

n = len(contribs)
NW = (n + 6) // 7
W = LEFT + NW*(CELL+GAP) + 6
H = TOP + 7*(CELL+GAP) + 22

# timing (seconds)
# REVEAL: total wave reveal time across 53 weeks (5.8s reveal)
REVEAL, DUR = 5.8, 0.55
maxorder = (NW-1) + 6*0.55

def render(theme):
    COLORS, GRAY, INK, FLASH = THEMES[theme]
    rects, labels = [], []
    sd = datetime.date.fromisoformat(contribs[0]["date"])
    last_m = None
    for wk in range(NW):
        d = sd + datetime.timedelta(days=wk*7)
        if d.month != last_m:
            last_m = d.month
            labels.append((wk, MONTHS[d.month-1]))
    # a partial first month has no room for its label
    if len(labels) > 1 and labels[1][0] - labels[0][0] < 3:
        labels.pop(0)
    labels = [f'<text class="lbl" x="{LEFT+wk*(CELL+GAP)}" y="{TOP-8}">{m}</text>' for wk, m in labels]
    for name, r in [("Mon",1),("Wed",3),("Fri",5)]:
        labels.append(f'<text class="lbl" x="2" y="{TOP+r*(CELL+GAP)+CELL-2}">{name}</text>')

    for i, c in enumerate(contribs):
        wk, row, lvl = i//7, i%7, c["level"]
        x = LEFT + wk*(CELL+GAP); y = TOP + row*(CELL+GAP)
        delay = round((wk + row*0.55)/maxorder * REVEAL, 3)
        cls = "c g" if lvl >= 1 else "c e"
        rects.append(
            f'<rect class="{cls}" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="{RAD}" '
            f'fill="{COLORS[lvl]}" style="animation-delay:{delay}s"/>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">
<style>
  text.lbl {{ fill:{GRAY}; font-size:13px; font-weight:600; }}
  text.total {{ fill:{INK}; font-size:15px; font-weight:700; }}
  .c {{ transform-box:fill-box; transform-origin:center; opacity:0; animation:pop {DUR}s ease-out both; }}
  .g {{ animation:pop {DUR}s ease-out both, flash {DUR+0.2}s ease-out both; }}
  @keyframes pop {{ 0%{{opacity:0;transform:scale(.1)}} 60%{{opacity:1;transform:scale(1.18)}} 100%{{opacity:1;transform:scale(1)}} }}
  @keyframes flash {{ 0%{{filter:brightness({FLASH})}} 45%{{filter:brightness({FLASH})}} 100%{{filter:brightness(1)}} }}
  @media (prefers-reduced-motion: reduce) {{ .c {{ opacity:1 !important; animation:none !important; }} }}
</style>
<rect width="{W}" height="{H}" fill="none"/>
{''.join(labels)}
{''.join(rects)}
<text class="total" x="{LEFT}" y="{H-6}">{total:,} contributions in the last year</text>
</svg>'''

for theme in THEMES:
    path = f"{os.path.splitext(OUT)[0]}-{theme}.svg"
    svg = render(theme)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {path}: {len(contribs)} days, {total:,} contributions, {len(svg)//1024} KB")
