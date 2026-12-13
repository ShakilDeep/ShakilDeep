"""Builds the profile card SVGs and README.md.

Edit the settings below, then run:  python build.py
To redo the ASCII portrait from a 24-bit BMP:  python build.py photo.bmp
"""
import hashlib
import json
import struct
import sys
import urllib.request
from html import escape
from itertools import groupby
from pathlib import Path

USERNAME = "ShakilDeep"

INFO = [  # (label, value); a label of None starts a new section
    ("OS", "Windows"),
    ("Uptime", "21+ years in software"),
    ("Role", "Software Engineer"),
    ("Focus", "AI, Data Science, ML"),
    ("IDE", "Claude Code"),
    (None, ""),
    ("Languages.Interests", "Python, Julia, Mojo, Go, Rust"),
    ("Architecture", "Scalable ML, System Design"),
    (None, "Highlights"),
    ("Dubai Police", "Face Matching, Plate Recognition"),
    ("BD Army", "Tank Simulation, Lead Architect"),
    ("Brac Dairy", "Architecture, Team Coordination"),
    ("Status", "Open to work, available now"),
    (None, "Contact"),
    ("Email", "shakil.uddin@yahoo.com"),
]

ABOUT = """I am a software engineer with over 21 years of experience in data-driven decision-making, \
artificial intelligence, and data science. I have helped organizations build scalable machine learning \
solutions that uncover insights, predict outcomes, and improve strategic decisions.

- Contributed to Dubai Police's advanced face-matching and vehicle plate recognition system
- Led the architectural design of the Bangladesh Army Tank Simulation Project
- Oversaw system architecture and team coordination for the Brac Dairy project

I am passionate about innovation, continuous learning, and delivering impactful technology solutions. \
I am currently looking for a role that matches my expertise."""

HERE = Path(__file__).parent
COLS, CHAR_W, LINE_H = 100, 3.25, 5.8
CROP = (35, 28, 355, 378)  # x0, y0, x1, y1 in photo pixels
OUTLINE = [  # head and shoulders, in photo pixels; everything outside is blank
    (135, 38), (190, 28), (248, 40), (285, 78), (303, 130), (296, 178), (294, 222),
    (284, 265), (268, 298), (282, 330), (325, 352), (342, 385), (345, 440), (150, 440),
    (80, 385), (90, 360), (125, 332), (98, 305), (82, 260), (66, 215), (74, 150),
    (78, 100), (102, 62),
]
RAMP = " .':-=+*cs#%@"
THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", text="#c9d1d9", key="#ffa657",
                 value="#a5d6ff", dim="#616e7f"),
    "light": dict(bg="#ffffff", border="#d0d7de", text="#24292f", key="#953800",
                  value="#0a3069", dim="#8c959f"),
}


def read_bmp(path):
    data = Path(path).read_bytes()
    offset = struct.unpack_from("<I", data, 10)[0]
    width, height = struct.unpack_from("<ii", data, 18)
    stride = (width * 3 + 3) & ~3
    rows = []
    for y in range(abs(height)):
        row = abs(height) - 1 - y if height > 0 else y
        line = data[offset + row * stride: offset + row * stride + width * 3]
        rows.append([0.114 * line[i] + 0.587 * line[i + 1] + 0.299 * line[i + 2]
                     for i in range(0, width * 3, 3)])
    return rows


def inside(x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def portrait(path):
    px = read_bmp(path)
    x0, y0, x1, y1 = CROP
    cw = (x1 - x0) / COLS
    ch = cw * LINE_H / CHAR_W
    grid = {}
    for r in range(int((y1 - y0) / ch)):
        for c in range(COLS):
            xs = range(int(x0 + c * cw), int(x0 + (c + 1) * cw))
            ys = range(int(y0 + r * ch), int(y0 + (r + 1) * ch))
            if inside(x0 + (c + .5) * cw, y0 + (r + .5) * ch):
                grid[r, c] = sum(px[y][x] for y in ys for x in xs) / (len(xs) * len(ys))
    # sharpen so eyes, nose and teeth survive the downscale
    sharp = {}
    for (r, c), v in grid.items():
        near = [grid[r + i, c + j] for i in range(-2, 3) for j in range(-2, 3) if (r + i, c + j) in grid]
        sharp[r, c] = v + 1.0 * (v - sum(near) / len(near))
    # levels taken from the face; the shirt is faded so it does not compete with it
    face = sorted(v for (r, c), v in sharp.items()
                  if ((x0 + c * cw - 205) / 75) ** 2 + ((y0 + r * ch - 190) / 100) ** 2 < 1)
    low, high = face[len(face) // 50], face[-len(face) // 50]
    tone = {}
    for (r, c), v in sharp.items():
        t = min(1, max(0, (v - low) / (high - low))) ** .75
        fade = min(1, max(0, (y0 + r * ch - 325) / 30))
        tone[r, c] = t * (1 - .55 * fade)
    art = {}
    for theme in THEMES:
        lines = []
        for r in range(int((y1 - y0) / ch)):
            line = ""
            for c in range(COLS):
                if (r, c) not in tone:
                    line += " "
                    continue
                t = tone[r, c] if theme == "dark" else 1 - tone[r, c]
                floor = 2 if theme == "dark" else 1  # keeps dark hair visible on a dark page
                line += RAMP[floor + round(t * (len(RAMP) - 1 - floor))]
            lines.append(line)
        art[theme] = lines
    (HERE / "portrait.json").write_text(json.dumps(art, indent=1))


def github_stats():
    if not USERNAME:
        return []
    def get(url):
        with urllib.request.urlopen(url, timeout=20) as reply:
            return json.load(reply)
    user = get(f"https://api.github.com/users/{USERNAME}")
    repos, page = [], 1
    while batch := get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&page={page}"):
        repos += batch
        page += 1
    return [(None, "GitHub Stats"),
            ("Repos", str(user["public_repos"])),
            ("Stars", str(sum(r["stargazers_count"] for r in repos))),
            ("Followers", str(user["followers"]))]


WIDTH, HEIGHT = 985, 530


def shaded(line):
    """Denser characters are also drawn more strongly, which keeps the face recognisable."""
    def level(ch):
        return round(.3 + .7 * RAMP.index(ch) / (len(RAMP) - 1), 1)
    return "".join(f'<tspan fill-opacity="{o}">{escape("".join(g))}</tspan>'
                   for o, g in groupby(line, key=level))


def card(theme, art, rows):
    c = THEMES[theme]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
           f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="Consolas, Menlo, monospace">',
           f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" '
           f'fill="{c["bg"]}" stroke="{c["border"]}"/>']
    ink = "#f0f6fc" if theme == "dark" else "#111111"
    char_w, line_h = 4.2, 7.5
    top = (HEIGHT - len(art) * line_h) / 2 + 6
    out += [f'<text x="16" y="{top + i * line_h:g}" font-size="7.4" font-weight="bold" fill="{ink}" '
            f'xml:space="preserve" textLength="{COLS * char_w:g}">{shaded(line)}</text>'
            for i, line in enumerate(art)]
    left, step, cols = 470, 20, 59

    def text(y, parts):
        spans = "".join(f'<tspan fill="{c[color]}">{escape(s)}</tspan>' for s, color in parts)
        length = sum(len(s) for s, _ in parts) * 8.4
        out.append(f'<text x="{left}" y="{y:g}" font-size="14" xml:space="preserve" '
                   f'textLength="{length:g}">{spans}</text>')

    def heading(y, title):
        text(y, [(title + " ", "text"), ("\u2500" * (cols - len(title) - 1), "dim")])

    y = (HEIGHT - len(rows) * step) / 2 + 4
    heading(y, f"{USERNAME.lower()}@github")
    for label, value in rows:
        y += step
        if label is None:
            if value:
                y += step * .5
                heading(y, "- " + value)
        else:
            dots = cols - len(label) - len(value) - 3
            assert dots > 0, f"too long for one line: {label}"
            text(y, [(label + ":", "key"), (" " + "." * dots + " ", "dim"), (value, "value")])
    out.append("</svg>")
    (HERE / f"card_{theme}.svg").write_text("\n".join(out), encoding="utf-8")


def commit_count():
    url = f"https://api.github.com/search/commits?q=author:{USERNAME}&per_page=1"
    with urllib.request.urlopen(url, timeout=20) as reply:
        return json.load(reply)["total_count"]


if len(sys.argv) > 1:
    portrait(sys.argv[1])
art = json.loads((HERE / "portrait.json").read_text())
stats = github_stats() + [("Commits", f"{commit_count():,}")]
rows = INFO + [row for row in stats if row[1] != "0"]  # hide empty counts
for theme in THEMES:
    card(theme, art[theme], rows)


def src(theme):  # the suffix changes with the content, so GitHub never shows a stale copy
    data = (HERE / f"card_{theme}.svg").read_bytes()
    return f"card_{theme}.svg?v={hashlib.md5(data).hexdigest()[:8]}"


(HERE / "README.md").write_text(f"""<picture>
  <source media="(prefers-color-scheme: dark)" srcset="{src("dark")}">
  <img width="100%" alt="Shakil Uddin, software engineer: AI and data science, open to work" src="{src("light")}">
</picture>
""", encoding="utf-8")
