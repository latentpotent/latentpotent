"""Build the GitHub profile with Python 3.10+ and the authenticated GitHub CLI."""

import json
import subprocess
from collections import Counter
from html import escape
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "dashboard"
LOGIN = "latentpotent"
START, END = "<!-- dashboard:start -->", "<!-- dashboard:end -->"
BREAKPOINT = "(max-width: 670px), (min-width: 768px) and (max-width: 959px)"

# The largest segment always uses the portfolio's Aqua Splash. The remaining
# hues stay distinct, including when a new language enters the top four.
# Tool name, badge width and fallback color index.
TOOLS = {
    "Python": (90, 1),
    "C++": (68, 0),
    "Shell": (75, 2),
    "CMake": (87, 3),
    "ROOT": (78, 5),
    "HTCondor": (105, 6),
}
PALETTE = ("#85CED1", "#84a5d5", "#a9cfaa", "#e3c397", "#9aabb9", "#c8b2dc", "#97c5e3")
ICONS = {
    "book": "M5 18V5a2 2 0 0 1 2-2h12v13H7a2 2 0 0 0 0 4h12v-4M8.5 6.5v6",
    "code": "M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
    "database": "M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0",
    "calendar": "M6 5h12a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3M8 3v4M16 3v4M3 10h18M8 15h1M13 15h1",
}

STYLE = """
:root {
  --panel:#f7fbfb; --line:#c3dcde; --ink:#15262a; --body:#34494f; --muted:#48646a;
  --accent:#087076; --outline:#49666c; --badge:#233d44;
}
@media (prefers-color-scheme:dark) {
  :root {
    --panel:#10181d; --line:#2b444a; --ink:#eff8f8; --body:#c4d6d9; --muted:#a0b9be;
    --accent:#85CED1; --outline:#10181d; --badge:#e1eff1;
  }
}
text {font:16px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; fill:var(--body)}
.stat {font-size:30px; font-weight:650; letter-spacing:-.7px; fill:var(--ink)}
.label {font-size:13px; letter-spacing:.45px; font-weight:550; fill:var(--muted)}
.title {font-size:19px; font-weight:650; fill:var(--ink)}
.small {font-size:14px; fill:var(--muted)}
.badge {font-size:14px; font-weight:550; fill:var(--badge)}
.card {fill:var(--panel); stroke:var(--line)}
.icon {stroke:var(--accent); stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; fill:none}
.dot {fill:currentColor; stroke:var(--outline); stroke-width:.65}
"""


def fetch():
    result = subprocess.run(
        [
            "gh",
            "api",
            "graphql",
            "--paginate",
            "--slurp",
            "-f",
            f"login={LOGIN}",
            "-F",
            "query=@scripts/profile.graphql",
        ],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    pages = json.loads(result.stdout)
    user = pages[0]["data"]["user"]
    repos = [r for page in pages for r in page["data"]["user"]["repositories"]["nodes"]]
    if user["login"] != LOGIN or not repos or any(p.get("errors") for p in pages):
        raise ValueError("Missing or incomplete GitHub profile data")
    return user, repos


def language_stats(repos):
    sizes = Counter()
    total = count = 0
    for repo in repos:
        languages = repo["languages"]
        if repo["isFork"] or repo["name"] == LOGIN or not languages["totalSize"]:
            continue
        count += 1
        total += languages["totalSize"]
        for item in languages["edges"]:
            sizes[item["node"]["name"]] += item["size"]
    if not total or sum(sizes.values()) != total:
        raise ValueError("Incomplete language data, keeping the previous dashboard")
    top = sizes.most_common(4)
    other = total - sum(size for _, size in top)
    if other:
        top.append(("Other", other))
    return count, len(sizes), total, [(name, 100 * size / total) for name, size in top]


class SVG:
    def __init__(self, width, height, title):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title">',
            f'<title id="title">{escape(title)}</title>',
            "<style>",
            STYLE.strip(),
        ]
        self.add("</style>")

    def add(self, markup):
        self.parts.append(markup)

    def text(self, x, y, label, kind="", anchor="start"):
        self.add(f'<text x="{x}" y="{y}" class="{kind}" text-anchor="{anchor}">{escape(str(label))}</text>')

    def card(self, x, y, w, h):
        self.add(f'<rect class="card" x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="9"/>')

    def icon(self, x, y, name, size=20):
        self.add(
            f'<path class="icon" transform="translate({x} {y}) scale({size / 24:.4f})" d="{ICONS[name]}"/>'
        )

    def pill(self, x, y, w, label, color):
        self.add(f'<g color="{color}" transform="translate({x} {y})">')
        self.add(
            f'<rect width="{w}" height="28" rx="14" fill="currentColor" fill-opacity=".12" '
            'stroke="currentColor" stroke-opacity=".52"/>'
        )
        self.add('<circle class="dot" cx="14" cy="14" r="4.5"/>')
        self.text(25, 19, label, "badge")
        self.add("</g>")

    def finish(self):
        xml = "\n".join([*self.parts, "</svg>", ""])
        ElementTree.fromstring(xml)
        return xml


def stack_card(svg, y, width, colors):
    svg.card(0, y, width, 208)
    svg.text(20, y + 34, "ML Engineer", "title")
    svg.text(20, y + 60, "Recommender Systems & AdTech")
    svg.text(20, y + 99, "CORE TECHNOLOGIES", "label")
    for i, (name, (chip_width, fallback)) in enumerate(TOOLS.items()):
        if i % 3 == 0:
            x = 20
        svg.pill(x, y + 115 + (i // 3) * 37, chip_width, name, colors.get(name, PALETTE[fallback]))
        x += chip_width + 9


def donut(svg, x, y, width, stats, colors):
    count, _, _, rows = stats
    svg.card(x, y, width, 208)
    cx, cy = x + 86, y + 89
    svg.add(f'<circle cx="{cx}" cy="{cy}" r="60" fill="none" stroke="var(--outline)" stroke-width="21.5"/>')
    offset = 0
    for i, (name, percent) in enumerate(rows):
        base = cy + (i - (len(rows) - 1) / 2) * 28
        svg.add(f'<g color="{colors[name]}">')
        svg.add(
            f'<circle cx="{cx}" cy="{cy}" r="60" pathLength="100" fill="none" stroke="currentColor" '
            f'stroke-width="20" stroke-dasharray="{percent:.6f} 100" stroke-dashoffset="{-offset:.6f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += percent
        svg.add(f'<circle class="dot" cx="{x + 183}" cy="{base}" r="5"/></g>')
        svg.text(x + 197, base + 5, name)
        svg.text(x + width - 20, base + 5, f"{percent:.1f}%", anchor="end")
    svg.text(cx, cy + 5, f"{count} repo" if count == 1 else f"{count} repos", "small", "middle")
    svg.text(x + 20, y + 190, "By code size · Excludes forks and profile repo", "small")


def overview(user, repos, stats, mobile, alt):
    width = 352 if mobile else 888
    section_y = 263 if mobile else 148
    cards_y = section_y + 18
    chart_y = cards_y + 220 if mobile else cards_y
    svg = SVG(width, chart_y + 208, alt)
    metrics = [
        ("book", len(repos), "PUBLIC REPOS"),
        ("code", stats[1], "LANGUAGES"),
        ("database", f"{stats[2] / 1e6:.1f} MB", "CODE SIZE"),
        ("calendar", user["createdAt"][:4], "JOINED"),
    ]
    columns, gap = (2, 12) if mobile else (4, 16)
    card_width = (width + gap) // columns - gap
    for i, (icon, number, label) in enumerate(metrics):
        x, y = (i % columns) * (card_width + gap), (i // columns) * (106 + gap)
        cx = x + card_width // 2
        svg.card(x, y, card_width, 106)
        svg.icon(cx - 10, y + 12, icon)
        svg.text(cx, y + 64, number, "stat", "middle")
        svg.text(cx, y + 89, label, "label", "middle")

    # Reuse the legend colors on matching tool badges.
    colors = {name: PALETTE[i] for i, (name, _) in enumerate(stats[3])}
    svg.icon(1, section_y - 17, "code")
    svg.text(30, section_y, "Tech stack & languages", "title")
    panel_width = width if mobile else (width - gap) // 2
    stack_card(svg, cards_y, panel_width, colors)
    donut(svg, width - panel_width, chart_y, panel_width, stats, colors)
    return svg.finish()


def build(user, repos):
    stats = language_stats(repos)
    values = ", ".join(f"{name} {pct:.1f}%" for name, pct in stats[3])
    alt = (
        f"Dongguk Kim · ML Engineer · Recommender Systems & AdTech. Joined {user['createdAt'][:4]}. "
        f"{len(repos)} public repositories. Tools include {', '.join(TOOLS)}. "
        f"{stats[1]} languages, {stats[2] / 1e6:.1f} MB across {stats[0]} public code repositories "
        f"excluding forks and the profile. {values}."
    )
    files = {
        "summary.svg": overview(user, repos, stats, False, alt),
        "summary-mobile.svg": overview(user, repos, stats, True, alt),
    }
    markup = [
        "<picture>",
        f'  <source media="{BREAKPOINT}" srcset="assets/dashboard/summary-mobile.svg">',
        f'  <img width="100%" src="assets/dashboard/summary.svg" alt="{escape(alt)}">',
        "</picture>",
    ]
    return files, "\n".join(markup)


def main():
    files, markup = build(*fetch())
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1 or original.index(START) > original.index(END):
        raise ValueError("Missing dashboard markers in README.md")
    before, after = original.split(START)[0], original.split(END)[1]
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, svg in files.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
    path.write_text(f"{before}{START}\n{markup}\n{END}{after}", encoding="utf-8")


if __name__ == "__main__":
    main()
