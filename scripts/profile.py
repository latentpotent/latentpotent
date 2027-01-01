"""Build the GitHub profile with Python 3.10+ and the authenticated GitHub CLI."""

import calendar
import json
import subprocess
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "dashboard"
LOGIN = "latentpotent"
START, END = "<!-- dashboard:start -->", "<!-- dashboard:end -->"
BREAKPOINT = "(max-width: 670px), (min-width: 768px) and (max-width: 959px)"

# Explicit selection and descriptions, independent of stars and commit frequency.
PROJECTS = {
    "KeywordDrivenVolatility": (
        "Python",
        ("Comparing stock forecasts with and without", "social media signals."),
        ("time series", "sentiment analysis"),
    ),
    "JETSCAPE": (
        "C++",
        ("A modular simulation framework for studying", "jets in heavy-ion collisions."),
        ("simulation", "heavy-ion physics"),
    ),
    "o2dihadron": (
        "C++",
        ("Measuring particle pair correlations in", "ALICE Run 3 collision data."),
        ("ALICE O2", "ROOT"),
    ),
    "Kiaf_SKKU": (
        "Shell",
        ("Running ALICE data analysis in parallel", "on a cluster with HTCondor."),
        ("batch processing", "HTCondor"),
    ),
}

# Dark and light palettes share a hue but use different text contrast.
COLORS = {
    "Python": ("#71b5ff", "#175ea3"),
    "C++": ("#ff8098", "#ad284d"),
    "Shell": ("#8cdb9f", "#1a7138"),
    "CMake": ("#f5cb65", "#865900"),
    "ROOT": ("#be9cff", "#6741ab"),
    "HTCondor": ("#78ded4", "#086860"),
    "Other": ("#be9cff", "#6741ab"),
}
TOOLS = ("Python", "C++", "Shell", "CMake", "ROOT", "HTCondor")
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
ICONS = {
    "book": "M5 18V5a2 2 0 0 1 2-2h12v13H7a2 2 0 0 0 0 4h12v-4M8.5 6.5v6",
    "code": "M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
    "database": "M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0",
    "calendar": "M6 5h12a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3V8a3 3 0 0 1 3-3M8 3v4M16 3v4M3 10h18M8 15h1M13 15h1",
    "activity": "M2 21V12H7V21ZM9.5 21V7H14.5V21ZM17 21V3H22V21Z",
    "bookmark": "M5 21V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16l-7-4z",
    "folder": "M2 7V6a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2ZM3 10H21",
    "arrow": "M5 19L19 5M6 5h13v13",
}

STYLE = """
:root {
  --panel:#f9fafb; --line:#d1d9e0; --ink:#1f2328; --body:#3d4752; --muted:#59636e;
  --accent:#087076; --idle:#e5eaf0; --l1:#aceebb; --l2:#4ac26b; --l3:#239a47; --l4:#116329;
}
@media (prefers-color-scheme:dark) {
  :root {
    --panel:#101419; --line:#30363d; --ink:#f0f6fc; --body:#c7d0da; --muted:#9ea9b5;
    --accent:#6cdece; --idle:#222a33; --l1:#19533b; --l2:#217f47; --l3:#32ac58; --l4:#57db70;
  }
}
text {font:15px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif; fill:var(--body)}
.stat {font-size:30px; font-weight:650; letter-spacing:-.7px; fill:var(--ink)}
.label {font-size:12px; letter-spacing:.55px; font-weight:550; fill:var(--muted)}
.title {font-size:19px; font-weight:650; fill:var(--ink)}
.name {font-size:18px; font-weight:650; fill:var(--accent)}
.description {font-size:16px}
.small {font-size:13px; fill:var(--muted)}
.badge {font-size:13px; font-weight:550; fill:currentColor}
.card {fill:var(--panel); stroke:var(--line)}
.icon {stroke:var(--muted); stroke-width:1.7; stroke-linecap:round; stroke-linejoin:round; fill:none}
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
        self.width = width
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title">',
            f'<title id="title">{escape(title)}</title>',
            "<style>",
            STYLE.strip(),
        ]
        for i, (dark, light) in enumerate(COLORS.values()):
            self.add(f".c{i} {{color:{light}}} @media (prefers-color-scheme:dark) {{.c{i} {{color:{dark}}}}}")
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

    def section(self, y, icon, label):
        self.icon(1, y - 17, icon, 20)
        self.text(30, y, label, "title")

    def pill(self, x, y, w, label, dot=True):
        color = color_class(label) if dot else ""
        self.add(f'<g class="{color}" transform="translate({x} {y})">')
        self.add(
            f'<rect width="{w}" height="26" rx="13" fill="currentColor" fill-opacity=".09" stroke="currentColor" stroke-opacity=".27"/>'
        )
        if dot:
            self.add('<circle cx="14" cy="13" r="4" fill="currentColor"/>')
        self.text(25 if dot else w / 2, 17.5, label, "badge", "start" if dot else "middle")
        self.add("</g>")

    def finish(self):
        xml = "\n".join([*self.parts, "</svg>", ""])
        ElementTree.fromstring(xml)
        return xml


def color_class(name):
    return f"c{list(COLORS).index(name if name in COLORS else 'Other')}"


def calendar_card(svg, cal, y, mobile):
    weeks = cal["weeks"]
    if not 52 <= len(weeks) <= 54:
        raise ValueError("Expected an annual contribution calendar")
    svg.section(y, "activity", "Contributions")
    count = cal["totalContributions"]
    svg.text(svg.width - 1, y, f"{count:,} in the last year", "small" if mobile else "", "end")
    y += 17
    svg.card(0, y, svg.width, 99 if mobile else 158)
    x0 = 13 if mobile else 55
    step = (svg.width - x0 - (12 if mobile else 16)) / len(weeks)
    y0 = y + (34 if mobile else 38)
    # Work in a 16-unit grid to keep month labels and cells aligned across year boundaries.
    svg.add(f'<g transform="translate({x0} {y0}) scale({step / 16:.6f})">')
    svg.add(
        '<defs><pattern id="days" width="16" height="16" patternUnits="userSpaceOnUse">'
        '<rect x="1" y="1" width="14" height="14" rx="3" fill="var(--idle)"/></pattern></defs>'
    )
    svg.add(f'<rect width="{16 * (len(weeks) - 1)}" height="112" fill="url(#days)"/>')
    svg.add(
        f'<rect x="{16 * (len(weeks) - 1)}" width="16" height="{16 * len(weeks[-1]["contributionDays"])}" fill="url(#days)"/>'
    )
    months = []
    for col, week in enumerate(weeks):
        for day in week["contributionDays"]:
            level = LEVELS.index(day["contributionLevel"])
            if level:
                svg.add(
                    f'<rect x="{16 * col + 1}" y="{16 * day["weekday"] + 1}" width="14" height="14" rx="3" fill="var(--l{level})"/>'
                )
            dt = date.fromisoformat(day["date"])
            fits = col < len(weeks) - (4 if mobile else 1)
            spaced = not months or col - months[-1][0] >= (7 if mobile else 3)
            if dt.day == 1 and fits and spaced:
                months.append((col, calendar.month_abbr[dt.month]))
    svg.add("</g>")
    for col, label in months:
        svg.text(round(x0 + step * col + 1, 1), y0 - 10, label, "small")
    if not mobile:
        for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
            svg.text(15, round(y0 + (row + 0.5) * step + 4, 1), label, "small")


def stack_card(svg, y, w):
    svg.card(0, y, w, 208)
    svg.text(20, y + 34, "ML Engineer", "title")
    svg.text(20, y + 60, "Recommender Systems & AdTech")
    svg.text(20, y + 99, "CORE TECHNOLOGIES", "label")
    widths = (90, 68, 75, 87, 78, 105)
    for i, (name, width) in enumerate(zip(TOOLS, widths)):
        if i % 3 == 0:
            x = 20
        svg.pill(x, y + 116 + (i // 3) * 36, width, name)
        x += width + 9


def donut(svg, x, y, w, stats):
    count, languages, size, rows = stats
    svg.card(x, y, w, 208)
    cx, cy = x + 91, y + 90
    offset = 0
    for i, (name, percent) in enumerate(rows):
        base = cy + (i - (len(rows) - 1) / 2) * 28
        svg.add(f'<g class="{color_class(name)}">')
        svg.add(
            f'<circle cx="{cx}" cy="{cy}" r="60" pathLength="100" fill="none" stroke="currentColor" '
            f'stroke-width="20" stroke-dasharray="{percent:.6f} 100" stroke-dashoffset="{-offset:.6f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += percent
        svg.add(f'<circle cx="{x + 190}" cy="{base}" r="5" fill="currentColor"/></g>')
        svg.text(x + 204, base + 5, name)
        svg.text(x + w - 20, base + 5, f"{percent:.1f}%", anchor="end")
    svg.text(cx, cy + 5, f"{languages} langs", "small", "middle")
    svg.text(x + 20, y + 190, f"{size / 1e6:.1f} MB of code · {count} public repos · forks excluded", "small")


def overview(user, repos, stats, mobile, alt):
    w = 388 if mobile else 888
    svg = SVG(w, 931 if mobile else 657, alt)
    metrics = [
        ("book", len(repos), "PUBLIC REPOS"),
        ("code", stats[1], "LANGUAGES"),
        ("database", f"{stats[2] / 1e6:.1f} MB", "CODE SIZE"),
        ("calendar", user["createdAt"][:4], "JOINED"),
    ]
    columns = 2 if mobile else 4
    gap = 12 if mobile else 16
    width = (w + gap) // columns - gap
    for i, (icon, number, label) in enumerate(metrics):
        x, y = (i % columns) * (width + gap), (i // columns) * 118
        cx = x + width // 2
        svg.card(x, y, width, 106)
        svg.icon(cx - 10, y + 12, icon)
        svg.text(cx, y + 64, number, "stat", "middle")
        svg.text(cx, y + 89, label, "label", "middle")
    calendar_card(
        svg, user["contributionsCollection"]["contributionCalendar"], 266 if mobile else 151, mobile
    )
    y = 425 if mobile else 371
    svg.section(y, "code", "Tech stack & languages")
    stack_card(svg, y + 18, w if mobile else 436)
    donut(svg, 0 if mobile else 452, y + (240 if mobile else 18), w if mobile else 436, stats)
    svg.section(y + (491 if mobile else 271), "bookmark", "Notable projects")
    return svg.finish()


def project(name, language, lines, tags):
    svg = SVG(436, 160, f"{name} · {language}. {' '.join(lines)}")
    svg.card(0, 0, 436, 150)
    svg.icon(18, 18, "folder", 18)
    svg.text(46, 33, name, "name")
    width = {"Python": 83, "C++": 67, "Shell": 73}[language]
    svg.pill(418 - width, 14, width, language)
    for i, line in enumerate(lines):
        svg.text(18, 65 + i * 21, line, "description")
    x = 18
    svg.add('<g style="color:var(--accent)">')
    for tag in tags:
        width = 24 + 7 * len(tag)
        svg.pill(x, 106, width, tag, dot=False)
        x += width + 8
    svg.add("</g>")
    svg.icon(397, 111, "arrow", 17)
    return svg.finish()


def build(user, repos):
    stats = language_stats(repos)
    contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    values = ", ".join(f"{name} {pct:.1f}%" for name, pct in stats[3])
    alt = (
        f"Dongguk Kim · ML Engineer · Recommender Systems & AdTech. Joined {user['createdAt'][:4]}. "
        f"{len(repos)} public repositories, {contributions} contributions in the last year. "
        f"Tools include {', '.join(TOOLS)}. {stats[1]} languages, {stats[2] / 1e6:.1f} MB across "
        f"{stats[0]} public code repositories excluding forks and the profile. {values}. Notable projects below."
    )
    files = {
        "overview.svg": overview(user, repos, stats, False, alt),
        "overview-mobile.svg": overview(user, repos, stats, True, alt),
    }
    markup = [
        "<picture>",
        f'  <source media="{BREAKPOINT}" srcset="assets/dashboard/overview-mobile.svg">',
        f'  <img width="100%" src="assets/dashboard/overview.svg" alt="{escape(alt)}">',
        "</picture>",
        "",
        '<p align="center">',
    ]
    visible = {r["name"] for r in repos if not r["isFork"]}
    for name, (language, lines, tags) in PROJECTS.items():
        if name not in visible:
            continue
        filename = f"{name}.svg"
        files[filename] = project(name, language, lines, tags)
        src = f"assets/dashboard/{filename}"
        text = escape(f"{name} · {language}. {' '.join(lines)}")
        markup.append(
            f'  <a href="https://github.com/{LOGIN}/{name}"><picture>'
            f'<source media="{BREAKPOINT}" width="100%" srcset="{src}#single">'
            f'<img width="49%" src="{src}" alt="{text}"></picture></a>'
        )
    markup.append("</p>")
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
    for repo in PROJECTS:
        if f"{repo}.svg" not in files:
            (ASSETS / f"{repo}.svg").unlink(missing_ok=True)
    path.write_text(f"{before}{START}\n{markup}\n{END}{after}", encoding="utf-8")


if __name__ == "__main__":
    main()
