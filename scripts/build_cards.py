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
                 plate="#2b3d4a", line="#4a5d69", top="#9be0e6", left="#63c5ce", right="#3b8b94", accent="#63c5ce"),
    "light": dict(ground="#eef0ec", hair="#cdd4d3", chip="#ffffff", text="#1c2830", muted="#4a575e",
                  plate="#ffffff", line="#c3cccb", top="#5fb6bf", left="#2b8791", right="#145b63", accent="#0f6f7a"),
}
WIDTH, PAD = 408, 22
WEEKS = 12
SHOW_GRADE = True         # False takes the grade off the numbers card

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


# What the grade needs on top. Asked separately, so if GitHub ever refuses it the other numbers still arrive.
GRADE_QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { totalCommitContributions totalPullRequestReviewContributions }
  pullRequests(first: 1) { totalCount } issues(first: 1) { totalCount } followers { totalCount } } }"""


def ask_github(query):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        answer = json.load(reply)
    if answer.get("errors"):
        raise RuntimeError(f"GitHub refused the question: {answer['errors']}")
    return answer


def ask_all():
    answer = ask_github(QUERY)
    if SHOW_GRADE:
        try:
            answer["grade"] = ask_github(GRADE_QUERY)["data"]["user"]
        except Exception as problem:
            print("No grade today:", problem)
    return answer


def grade(g, stars):
    """The grade of the well-known GitHub Readme Stats card, by the same formula (its calculateRank.js).
    Each number is compared with a typical one, weighted, and added up. S is the best, C the lowest."""
    def often(n, typical): return 1 - 2 ** -(n / typical)
    def rare(n, typical): return n / typical / (1 + n / typical)
    year = g["contributionsCollection"]
    score = (2 * often(year["totalCommitContributions"], 250) + 3 * often(g["pullRequests"]["totalCount"], 50)
             + often(g["issues"]["totalCount"], 25) + often(year["totalPullRequestReviewContributions"], 2)
             + 4 * rare(stars, 50) + rare(g["followers"]["totalCount"], 10)) / 12
    place = 100 * (1 - score)
    steps = ((1, "S"), (12.5, "A+"), (25, "A"), (37.5, "A-"), (50, "B+"), (62.5, "B"), (75, "B-"), (87.5, "C+"))
    return next((name for limit, name in steps if place <= limit), "C")


def read_numbers(answer):
    user = answer["data"]["user"]
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in calendar["weeks"]]
    longest = run = 0
    for _, count in (day for week in weeks for day in week):
        run = run + 1 if count else 0
        longest = max(longest, run)
    stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])
    return dict(total=calendar["totalContributions"], longest=longest, weeks=weeks[-WEEKS:],
                repos=user["repositories"]["totalCount"], stars=stars,
                grade=grade(answer["grade"], stars) if SHOW_GRADE and answer.get("grade") else None)


def draw_numbers(n, height):
    """The year leads, the three smaller facts stay quiet beside it."""
    side = [(str(n["longest"]), "days, longest streak"), (f'{n["stars"]:,}', "stars on my repos"),
            (str(n["repos"]), "public repos")]
    x, step = 214, (height - 2 * PAD) / 3
    total = f'{n["total"]:,}'
    size = min(76, (x - PAD - 24) / text_width(total, 1, 500))      # a longer number gets smaller, so it still fits
    low = PAD + step * 2                     # with a grade, the year stands above this line and the grade below
    mid = (PAD + low) / 2 + 6 if n["grade"] else height / 2 + 14
    for theme, t in THEMES.items():
        body = [text(total, PAD - 2, mid, size, t["text"], 500),
                text("contributions in a year", PAD, mid + 30, 14, t["muted"])]
        if n["grade"]:
            body.append(f'<path d="M{PAD} {low:.1f}H{x - 24}" stroke="{t["hair"]}"/>'
                        + text(n["grade"], PAD, low + step / 2 + 2, 28, t["text"], 500)
                        + text("activity grade", PAD, low + step / 2 + 22, 14, t["muted"]))
        for i, (value, label) in enumerate(side):
            y = PAD + step * i
            if i:
                body.append(f'<path d="M{x} {y:.1f}H{WIDTH - PAD}" stroke="{t["hair"]}"/>')
            body.append(text(value, x, y + step / 2 + 2, 28, t["text"], 500)
                        + text(label, x, y + step / 2 + 22, 14, t["muted"]))
        card("stats-numbers", "GitHub numbers", height, "".join(body), theme)


def mix(a, b, k):
    """Colour a, moved towards colour b by k (0 to 1)."""
    pair = [(int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * k):02x}" for p, q in pair)


def draw_weeks(n, height):
    """The last 12 weeks as a small isometric city · one plate a day, taller for more contributions.
    It runs from the oldest week, back left, to this week, front right. Three things say so:
    the two labels, the month names on the floor, and the colour, which gets stronger towards today."""
    hw, hh = 15.0, 8.66                     # half a plate, wide and high (true isometric)
    ox, oy = 7 * hw + 71, 71                # the far corner
    weeks = n["weeks"]
    peak = max([c for w in weeks for _, c in w] + [1])
    last = len(weeks) - 1
    today = weeks[-1][-1][0]

    def at(col, row, z=0.0):
        return ox + (col - row) * hw, oy + (col + row) * hh - z

    def poly(points, fill, extra=""):
        return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" fill="{fill}"{extra}/>'

    def on_floor(s, col, row, size, fill):
        """Text lying on the floor, along the weeks."""
        x, y = at(col, row)
        k = 1 / (hw * hw + hh * hh) ** .5
        return (f'<g transform="matrix({hw * k:.4f} {hh * k:.4f} {-hw * k:.4f} {hh * k:.4f} {x:.1f} {y:.1f})">'
                + text(s, 0, 0, size, fill, 500) + "</g>")

    def day_name(iso):
        d = date.fromisoformat(iso)
        return f"{d.day} {d:%b}"

    active = sum(1 for w in weeks for _, c in w if c)
    for theme, t in THEMES.items():
        body = [text("Last 12 weeks", PAD, 37, 18, t["text"], 500),
                text(f"{active} active days", WIDTH - PAD, 37, 14, t["muted"], anchor="end")]

        # month names on the floor, each at the week its first day falls in
        starts = [date.fromisoformat(w[-1][0]) for w in weeks]
        months = [(c, d) for c, d in enumerate(starts) if c == 0 or d.month != starts[c - 1].month]
        if len(months) > 1 and months[1][0] < 2:
            months.pop(0)                    # the first month has no room before the next one
        for col, first in months:
            body.append(on_floor(f"{first:%b}", col + .1, 8.05, 14, t["muted"]))

        for col, week in enumerate(weeks):
            old = .62 * (1 - col / last) if last else 0
            top, left, right = (mix(t[k], t["ground"], old) for k in ("top", "left", "right"))
            blocks = []
            for day, count in week:
                row = (date.fromisoformat(day).weekday() + 1) % 7      # Sunday first, like GitHub
                g = .08
                c, r, c2, r2 = col + g, row + g, col + 1 - g, row + 1 - g
                if not count:
                    body.append(poly([at(c, r), at(c2, r), at(c2, r2), at(c, r2)], t["plate"],
                                     f' stroke="{t["line"]}" stroke-width=".7"'))
                    continue
                z = 5 + 43 * (count / peak) ** .6
                blocks.append(poly([at(c, r2), at(c2, r2), at(c2, r2, z), at(c, r2, z)], left)
                              + poly([at(c2, r2), at(c2, r), at(c2, r, z), at(c2, r2, z)], right)
                              + poly([at(c, r, z), at(c2, r, z), at(c2, r2, z), at(c, r2, z)], top))
            body += blocks

        # the two ends, in words
        body.append(text("Oldest week", PAD, 82, 14, t["text"], 500) + text(day_name(weeks[0][0][0]), PAD, 100, 14, t["muted"])
                    + text("This week", WIDTH - PAD, 222, 14, t["accent"], 500, "end")
                    + text(day_name(today), WIDTH - PAD, 240, 14, t["muted"], anchor="end"))
        card("stats-weeks", "Contributions in the last 12 weeks, oldest week at the back left, this week at the front right",
             height, "".join(body), theme)


if __name__ == "__main__":
    (ROOT / "cards").mkdir(exist_ok=True)
    answer = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if len(sys.argv) > 1 else ask_all()
    numbers = read_numbers(answer)
    draw_stack()
    draw_numbers(numbers, 262)
    draw_weeks(numbers, 262)
    print({k: v for k, v in numbers.items() if k != "weeks"})
