"""Draws the four cards in the profile README, in a dark and a light version each.

  python scripts/build_cards.py            asks GitHub for today's numbers (needs GITHUB_TOKEN)
  python scripts/build_cards.py data.json  uses a saved answer instead, for a test on your PC

To change the tech stack, edit STUDIO and PERSONAL below and commit.
Letters are drawn as shapes from glyphs.json (IBM Plex Sans), so no font has to load on GitHub.
Only Python's standard library is used.
"""
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

USER = "paraminder-dhiman"

# name, colour of the small square · languages use GitHub's own language colours
STUDIO = ("At the studio", [
    ("3ds Max", "#2fb5a8"), ("MaxScript", "#00a6a6"), ("Python", "#3572a5"),
    ("Houdini", "#ff6b35"), ("Anvil", "#a9b4b6"), ("Blender", "#ea7600"),
    ("MotionBuilder", "#8cbf3f"), ("Perforce", "#4c7dd9"), ("Photoshop", "#31a8ff"),
    ("Maya", "#37a5cc"), ("Premiere Pro", "#b58cff"),
])
PERSONAL = ("In my own projects", [
    ("Blender", "#ea7600"), ("Geometry Nodes", "#00d6a3"), ("Unreal Engine 5", "#a9b4b6"),
    ("Python", "#3572a5"), ("HLSL", "#aace60"), ("GLSL", "#5686a5"), ("OSL", "#c78bff"),
    ("TypeScript", "#3178c6"), ("Three.js", "#e2c14d"), ("FastAPI", "#05998b"),
    ("Docker", "#2496ed"), ("DaVinci Resolve", "#e0607e"),
])

THEMES = {
    "dark": dict(ground="#212f3a", hair="#3d4e59", chip="#2b3d4a", text="#e2e5e1", muted="#a9b4b6",
                 plate="#2b3d4a", line="#4a5d69", top="#9be0e6", left="#63c5ce", right="#3b8b94"),
    "light": dict(ground="#eef0ec", hair="#cdd4d3", chip="#ffffff", text="#1c2830", muted="#4a575e",
                  plate="#ffffff", line="#c3cccb", top="#5fb6bf", left="#2b8791", right="#145b63"),
}
WIDTH, PAD = 408, 22
WEEKS = 12

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / "scripts" / "glyphs.json").read_text(encoding="utf-8"))


# --- text as shapes -------------------------------------------------------------------------

def text_width(s, size, weight=400):
    return sum(GLYPHS[str(weight)][c][0] for c in s) * size / 1000


def text(s, x, y, size, fill, weight=400, anchor="start"):
    if anchor == "end":
        x -= text_width(s, size, weight)
    k, out = size / 1000, []
    for c in s:
        width, d = GLYPHS[str(weight)][c]
        if d:
            out.append(f'<path transform="translate({x:.2f} {y:.2f}) scale({k:.4f} {-k:.4f})" d="{d}"/>')
        x += width * k
    return f'<g fill="{fill}">{"".join(out)}</g>'


def card(name, title, height, body, theme):
    t = THEMES[theme]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
           f'viewBox="0 0 {WIDTH} {height}" role="img"><title>{title}</title>'
           f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="6" '
           f'fill="{t["ground"]}" stroke="{t["hair"]}"/>{body}</svg>\n')
    (ROOT / "cards" / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8")


# --- tech stack -----------------------------------------------------------------------------

def chip_rows(items):
    """Places the chips left to right and wraps them inside the card."""
    x, y, placed = PAD, 58, []
    for name, colour in items:
        w = 32 + text_width(name, 15)
        if x + w > WIDTH - PAD:
            x, y = PAD, y + 38
        placed.append((name, colour, x, y, w))
        x += w + 8
    return placed, y + 30 + PAD


def draw_stack():
    height = max(chip_rows(items)[1] for _, items in (STUDIO, PERSONAL))
    for name, (title, items) in (("stack-studio", STUDIO), ("stack-personal", PERSONAL)):
        for theme, t in THEMES.items():
            body = [text(title, PAD, 37, 18, t["text"], 500)]
            for label, colour, x, y, w in chip_rows(items)[0]:
                body.append(f'<rect x="{x + .5:.1f}" y="{y + .5}" width="{w - 1:.1f}" height="29" rx="4" '
                            f'fill="{t["chip"]}" stroke="{t["hair"]}"/>'
                            f'<rect x="{x + 11:.1f}" y="{y + 11}" width="8" height="8" rx="1.5" fill="{colour}"/>'
                            + text(label, x + 25, y + 20.3, 15, t["text"]))
            card(name, title, height, "".join(body), theme)


# --- GitHub numbers ---------------------------------------------------------------------------

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions
    weeks { contributionDays { date contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
    totalCount nodes { stargazerCount } } } }"""


def ask_github():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        answer = json.load(reply)
    if answer.get("errors"):
        sys.exit(f"GitHub refused the question: {answer['errors']}")
    return answer


def read_numbers(answer):
    user = answer["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in calendar["weeks"]]
    longest = run = 0
    for _, count in (day for week in weeks for day in week):
        run = run + 1 if count else 0
        longest = max(longest, run)
    return dict(total=calendar["totalContributions"], longest=longest, weeks=weeks[-WEEKS:],
                repos=user["repositories"]["totalCount"],
                stars=sum(r["stargazerCount"] for r in user["repositories"]["nodes"]))


def draw_numbers(n, height):
    cells = [(f'{n["total"]:,}', "contributions in a year"), (str(n["longest"]), "days, longest streak"),
             (f'{n["stars"]:,}', "stars on my repos"), (str(n["repos"]), "public repos")]
    mid_x, mid_y = WIDTH / 2, height / 2
    for theme, t in THEMES.items():
        body = [f'<path d="M{mid_x} {PAD}V{height - PAD}M{PAD} {mid_y}H{WIDTH - PAD}" stroke="{t["hair"]}"/>']
        for i, (value, label) in enumerate(cells):
            x = PAD + 2 if i % 2 == 0 else mid_x + PAD
            y = mid_y * (i // 2) + mid_y / 2
            body.append(text(value, x, y + 4, 40, t["text"], 500) + text(label, x, y + 28, 14, t["muted"]))
        card("stats-numbers", "GitHub numbers", height, "".join(body), theme)


def draw_weeks(n, height):
    """The last 12 weeks as a small isometric city · one plate a day, taller for more contributions."""
    hw, hh = 15.6, 9.0                      # half a plate, wide and high (true isometric)
    ox, oy = 7 * hw + 56, 72                # the far corner
    peak = max([c for w in n["weeks"] for _, c in w] + [1])

    def at(col, row, z=0.0):
        return ox + (col - row) * hw, oy + (col + row) * hh - z

    def poly(points, fill, extra=""):
        return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="{fill}"{extra}/>'

    active = sum(1 for w in n["weeks"] for _, c in w if c)
    for theme, t in THEMES.items():
        body = [text("Last 12 weeks", PAD, 37, 18, t["text"], 500),
                text(f"{active} active days", WIDTH - PAD, 37, 14, t["muted"], anchor="end")]
        for col, week in enumerate(n["weeks"]):
            for day, count in week:
                row = (date.fromisoformat(day).weekday() + 1) % 7      # Sunday first, like GitHub
                g = .08
                c, r, c2, r2 = col + g, row + g, col + 1 - g, row + 1 - g
                if not count:
                    body.append(poly([at(c, r), at(c2, r), at(c2, r2), at(c, r2)], t["plate"],
                                     f' stroke="{t["line"]}" stroke-width=".7"'))
                    continue
                z = 5 + 45 * (count / peak) ** .6
                body.append(poly([at(c, r2), at(c2, r2), at(c2, r2, z), at(c, r2, z)], t["left"])
                            + poly([at(c2, r2), at(c2, r), at(c2, r, z), at(c2, r2, z)], t["right"])
                            + poly([at(c, r, z), at(c2, r, z), at(c2, r2, z), at(c, r2, z)], t["top"]))
        card("stats-weeks", "Contributions in the last 12 weeks", height, "".join(body), theme)


if __name__ == "__main__":
    (ROOT / "cards").mkdir(exist_ok=True)
    answer = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else ask_github()
    numbers = read_numbers(answer)
    draw_stack()
    draw_numbers(numbers, 262)
    draw_weeks(numbers, 262)
    print({k: v for k, v in numbers.items() if k != "weeks"})
