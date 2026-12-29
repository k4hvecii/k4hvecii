#!/usr/bin/env python3
"""Draw the K4 pixel profile: assets/k4/*.svg and the generated parts of README.md.

Reads only data/*.json, so it runs without a token:  python3 scripts/render_pixels.py
"""
import datetime as dt
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/k4"

# Ink and paper come from the logo. Coffee is used only where a pixel is data.
INK, PAPER, MUTED, EMPTY = "#131416", "#fcfcfc", "#a3a6ad", "#26282c"
COFFEE = ["#6b4530", "#96643f", "#c48a57", "#f0c592"]
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

FONT = {
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "4": "#..#. #..#. #..#. ##### ...#. ...#. ...#.",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "C": ".#### #.... #.... #.... #.... #.... .####",
    "I": "### .#. .#. .#. .#. .#. ###",
    ".": ". . . . . . #",
    "0": ".###. #...# #...# #...# #...# #...# .###.",
    "1": ".#. ##. .#. .#. .#. .#. ###",
    "2": "####. ....# ....# .###. #.... #.... #####",
    "3": "####. ....# ....# .###. ....# ....# ####.",
    "5": "##### #.... #.... ####. ....# ....# ####.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. ..#.. ..#.. ..#..",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    "%": "##..# ##..# ...#. ..#.. .#... #..## #..##",
}

# The logo, traced cell for cell (12 x 15).
MUG = """
............
............
............
............
............
............
.########...
#.......###.
#.......#..#
#.......#..#
#.......#..#
#.......###.
#.......#...
##.....##...
.#######....
"""
STEAM = [
    [(3, 0), (2, 1), (2, 2), (3, 3), (3, 4), (7, 1), (6, 2), (6, 3), (7, 4)],
    [(2, 0), (3, 1), (3, 2), (2, 3), (2, 4), (6, 1), (7, 2), (7, 3), (6, 4)],
]
MUG_CAPACITY = 47

ICONS = {
    "flask": """
...######...
....#..#....
....#..#....
....#..#....
...#....#...
...#....#...
..#......#..
..#.####.#..
.#.######.#.
.#.######.#.
.#........#.
..########..""",
    "yhmod": """
.....##.....
...##..##...
.##......##.
.#........#.
.#......#.#.
.#.....#..#.
.#.#..#...#.
.#..##....#.
..#......#..
..#......#..
...##..##...
.....##.....""",
    "yh-ticket": """
............
............
############
#......#...#
#.####.....#
.#.....#..#.
.#........#.
#.####.#...#
#..........#
############
............
............""",
    "vps-control": """
############
#..........#
#.#.#..###.#
#..........#
############
#..........#
#.#.#..###.#
#..........#
############
.....##.....
.....##.....
..########..""",
    "discordjs-v14-production-template": """
.########...
.#......##..
.#......###.
.#........#.
.#..#..#..#.
.#.#....#.#.
.#.#....#.#.
.#..#..#..#.
.#........#.
.#........#.
.#........#.
.##########.""",
    "k4hvecii.github.io": """
############
#.#.#......#
############
#..........#
#.####.###.#
#.#..#.....#
#.#..#.###.#
#.####.....#
#......###.#
#..........#
############
............""",
}
DEFAULT_ICON = """
............
..##....##..
.#........#.
.#........#.
.#........#.
#..........#
#..........#
.#........#.
.#........#.
.#........#.
..##....##..
............"""


def esc(value):
    return html.escape(str(value), quote=True)


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def write(path, text):
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\n")


def cells(grid):
    for y, row in enumerate(grid.split()):
        for x, mark in enumerate(row):
            if mark == "#":
                yield x, y


def pixels(points, size, ox=0, oy=0):
    """One path for many cells, so neighbours never show a seam."""
    return "".join(f"M{ox + x * size} {oy + y * size}h{size}v{size}h-{size}z" for x, y in points)


def word(text):
    points, x = [], 0
    for char in text:
        glyph = FONT[char]
        points += [(x + cx, cy) for cx, cy in cells(glyph)]
        x += len(glyph.split()[0]) + 1
    return points, x - 1


def plate(w, h, n, fill=INK, inset=0):
    """Rectangle with the logo's one-cell notched corners."""
    i, r, b = inset, w - inset, h - inset
    return (f'<path fill="{fill}" d="M{i + n} {i}H{r - n}V{i + n}H{r}V{b - n}H{r - n}V{b}'
            f'H{i + n}V{b - n}H{i}V{i + n}H{i + n}z"/>')


def svg(w, h, title, body, style=""):
    css = f"<style>{style}</style>" if style else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}" shape-rendering="crispEdges">'
            f"<title>{esc(title)}</title>{css}{body}</svg>")


def hero(stats):
    recent = stats["summary"]["velocity"]["recent_28d"]
    c = 12
    mx, my = 5 * c, 5 * c
    # Fill from the bottom row up, each row from the centre out.
    inside = [(x, y) for y in range(13, 6, -1) for x in sorted(range(1, 8), key=lambda v: abs(v - 4))
              if (x, y) not in ((1, 13), (7, 13))]
    coffee = "".join(
        f'<path class="c" style="animation-delay:{300 + i * 28}ms" fill="{COFFEE[2] if y > 7 else COFFEE[3]}" '
        f'd="{pixels([(x, y)], c, mx, my)}"/>'
        for i, (x, y) in enumerate(inside[:recent]))
    letters, _ = word("K4HVE.CI")
    noun = "contribution" if recent == 1 else "contributions"
    if recent == 0:
        caption = "Mug's empty. No contributions in 28 days."
    elif recent >= MUG_CAPACITY:
        caption = f"Mug's full: {recent} {noun} in 28 days."
    else:
        caption = f"{recent} {noun} in 28 days, one pixel each."
    style = (
        ".b{opacity:0}@media (prefers-reduced-motion:no-preference){"
        ".a{animation:s 1.8s step-end infinite}.b{animation:s 1.8s -.9s step-end infinite}"
        ".c{animation:p .01s step-end both}"
        "@keyframes s{0%{opacity:1}50%,100%{opacity:0}}@keyframes p{from{opacity:0}to{opacity:1}}}")
    body = (
        plate(840, 300, c) + coffee
        + f'<path fill="{PAPER}" d="{pixels(cells(MUG), c, mx, my)}"/>'
        + "".join(f'<path class="{k}" fill="{PAPER}" d="{pixels(f, c, mx, my)}"/>' for k, f in zip("ab", STEAM))
        + f'<path fill="{PAPER}" d="{pixels(letters, c, 22 * c, 9 * c)}"/>'
        + f'<text x="{22 * c}" y="{19 * c + 9}" fill="{MUTED}" font-family="{MONO}" font-size="19">{esc(caption)}</text>')
    return svg(840, 300, f"K4HVE.CI, a pixel coffee mug. {caption}", body, style)


def activity(stats):
    s = stats["summary"]
    days = stats["contribution_days"]
    c, step = 12, 14
    x0, y0 = 49, 158
    figures = [(str(s["contributions"]), "in the last 365 days"),
               (f'{s["weekend_percentage"]}%', "of them on weekends"),
               (str(s["longest_streak"]), "days, longest streak")]
    out = [plate(840, 304, c)]
    for i, (value, label) in enumerate(figures):
        x = x0 + i * 266
        out.append(f'<path fill="{PAPER}" d="{pixels(word(value)[0], 7, x, 42)}"/>'
                   f'<text x="{x}" y="121" fill="{MUTED}" font-family="{MONO}" font-size="16">{label}</text>')

    first = dt.date.fromisoformat(days[0]["date"])
    sunday = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    peak = max((d["count"] for d in days), default=0)
    levels = {k: [] for k in range(5)}
    months, last_label = [], -9
    for d in days:
        date = dt.date.fromisoformat(d["date"])
        week, row = divmod((date - sunday).days, 7)
        level = 0 if d["count"] <= 0 else min(4, 1 + int(3.999 * d["count"] / peak))
        levels[level].append((week, row))
        if date.day == 1 and week - last_label > 3 and week < 51:
            months.append((week, date.strftime("%b")))
            last_label = week
    for level, points in levels.items():
        path = "".join(f"M{x0 + w * step} {y0 + r * step}h12v12h-12z" for w, r in points)
        if path:
            out.append(f'<path fill="{EMPTY if level == 0 else COFFEE[level - 1]}" d="{path}"/>')
    for week, name in months:
        out.append(f'<text x="{x0 + week * step}" y="{y0 + 7 * step + 21}" fill="{MUTED}" '
                   f'font-family="{MONO}" font-size="14">{name}</text>')
    title = ", ".join(f"{v} {label}" for v, label in figures).replace(" in the", " contributions in the", 1)
    return svg(840, 304, f"GitHub activity: {title}", "".join(out))


def icon(name):
    return svg(64, 64, name, plate(64, 64, 4)
               + f'<path fill="{PAPER}" d="{pixels(cells(ICONS.get(name, DEFAULT_ICON)), 4, 8, 8)}"/>')


def button(label, solid):
    w = 40 + round(len(label) * 9.7)
    fill, text = (PAPER, INK) if solid else (INK, PAPER)
    edge = INK if solid else PAPER
    body = (plate(w, 44, 4, edge) + plate(w, 44, 4, fill, 4)
            + f'<text x="{w / 2}" y="27.5" text-anchor="middle" fill="{text}" font-family="{MONO}" '
              f'font-size="16" font-weight="600">{esc(label)}</text>')
    return svg(w, 44, label, body)


def row(name, content):
    # GitHub shrinks images inside narrow tables; unbreakable spaces hold the column open.
    hold = "&nbsp;" * 14
    return (f'  <tr>\n    <td width="96" align="center"><img src="assets/k4/icon-{name}.svg" width="64" height="64" alt="" /><br />{hold}</td>\n'
            f'    <td width="744">{content}</td>\n  </tr>')


def table(rows):
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def main():
    stats, profile = load("github-stats.json"), load("profile.json")
    systems, stack = load("systems.json"), load("stack.json")
    # Only link repositories a visitor can open.
    public = set(stats.get("public_repo_names") or [r["name"] for r in stats["top_repositories"]])
    projects = [p for p in load("projects.json") if p["id"] in public]

    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "hero.svg", hero(stats))
    write(OUT / "activity.svg", activity(stats))
    write(OUT / "button-site.svg", button(re.sub(r"^https?://|/$", "", profile["site"]), True))
    write(OUT / "button-mail.svg", button(profile["contact"], False))
    for item in systems + projects:
        write(OUT / f"icon-{item['id']}.svg", icon(item["id"]))

    width = max(map(len, stack)) + 4
    sections = {
        "intro": esc(profile["tagline"]),
        "systems": table(row(s["id"], f'<b>{esc(s["name"])}</b> <code>{esc(s["status"])}</code><br />'
                             f'{esc(s["description_en"])}<br /><sub>{esc(" · ".join(s["stack"]))}</sub>')
                         for s in systems),
        "public": table(row(p["id"], f'<a href="{esc(p["url"])}"><b>{esc(p["title"])}</b></a><br />'
                            f'{esc(p["description"])}') for p in projects),
        "stack": "```text\n" + "\n".join(f"{k} {'.' * (width - len(k))} {', '.join(v)}"
                                           for k, v in stack.items()) + "\n```",
    }
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    for key, content in sections.items():
        pattern = rf"(<!-- k4:{key} -->\n).*?(<!-- /k4:{key} -->)"
        text, found = re.subn(pattern, lambda m: m[1] + content + "\n" + m[2], text, flags=re.S)
        if found != 1:
            raise SystemExit(f"README.md needs exactly one k4:{key} block")
    write(readme, text)


if __name__ == "__main__":
    main()
