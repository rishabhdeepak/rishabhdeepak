"""Draw a 3D contribution city from a GitHub profile.

Each day is one plot. Taller building = more contributions that day.
Run: python scripts/build_city.py
Output: assets/contribution-city.svg
"""

import json
import math
import os
import random
import re
import urllib.request

USER = "rishabhdeepak"
NAME = "Rishabh"
URL = "https://github.com/users/{}/contributions".format(USER)
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "contribution-city.svg")
CACHE = os.path.join(os.environ.get("TEMP", "/tmp"), "contrib-{}.html".format(USER))

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "readme_template.md")
README = os.path.join(HERE, "..", "README.md")
API = "https://api.github.com/users/{}/repos?per_page=100&sort=pushed"
PROFILE_URL = "https://github.com/{}"

TILE_W = 9.0      # half width of one plot
TILE_H = 4.5      # half depth of one plot
MAX_H = 104.0     # tallest tower, in svg units


def get(url):
    headers = {"User-Agent": "readme-builder", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8")


def esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


EMOJI = ["📈", "✈️", "🐍", "🛠️", "📦", "🌱"]
LANG_ICONS = {
    "python": "python", "javascript": "js", "typescript": "ts", "html": "html",
    "css": "css", "java": "java", "c": "c", "c++": "cpp", "c#": "cs",
    "shell": "bash", "bash": "bash", "jupyter notebook": "jupyter", "go": "go",
    "rust": "rust", "php": "php", "ruby": "ruby", "kotlin": "kotlin",
    "swift": "swift", "sql": "mysql", "dockerfile": "docker", "dart": "dart",
}


def repo_data():
    """Pinned repos first, then the rest by stars. Empty list if GitHub says no."""
    pinned = []
    try:
        pinned = re.findall(r'class="repo"\s*>\s*([\w.\-]+)\s*</span>', get(PROFILE_URL.format(USER)))
    except Exception:
        pass
    try:
        data = json.loads(get(API.format(USER)))
    except Exception:
        return []
    by_name = {r["name"]: r for r in data if not r.get("archived")}
    out = [by_name.pop(n) for n in pinned if n in by_name and n != USER]
    rest = sorted(
        [r for n, r in by_name.items() if n != USER],
        key=lambda r: (-r.get("stargazers_count", 0), r["name"]),
    )
    return out + rest


def project_cell(repo, index):
    name = " ".join(part.capitalize() for part in repo["name"].replace("_", "-").split("-"))
    desc = (repo.get("description") or "").strip()
    if not desc:
        desc = "No description yet. Open the repo to see the code."
    codes = []
    if repo.get("language"):
        codes.append("<code>{}</code>".format(esc(repo["language"])))
    if repo.get("fork"):
        codes.append("<code>fork</code>")
    if repo.get("stargazers_count"):
        codes.append("<code>★ {}</code>".format(repo["stargazers_count"]))
    return (
        '<td width="50%" valign="top">\n'
        "  <h3>{} {}</h3>\n"
        "  <p>{}</p>\n"
        "  <p>{}</p>\n"
        '  <a href="{}">View repo →</a>\n'
        "</td>"
    ).format(EMOJI[index % len(EMOJI)], esc(name), esc(desc), " ".join(codes), esc(repo["html_url"]))


def project_table(repos):
    cells = [project_cell(r, i) for i, r in enumerate(repos[:4])]
    if len(cells) % 2:
        cells.append(
            '<td width="50%" valign="top">\n'
            "  <h3>🛠️ More to come</h3>\n"
            "  <p>New scripts and tools go here as I build them.</p>\n"
            '  <a href="https://github.com/{}?tab=repositories">All repositories →</a>\n'
            "</td>".format(USER)
        )
    rows = [
        "<tr>\n" + "\n".join(cells[i:i + 2]) + "\n</tr>"
        for i in range(0, len(cells), 2)
    ]
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def star_badges(repos):
    best = [r for r in repos if r.get("stargazers_count")][:4]
    out = [
        '  <a href="{u}"><img src="https://img.shields.io/github/stars/{user}/{n}?style=flat-square&label=stars&color={c}" alt="{n} stars" /></a>'.format(
            u=esc(r["html_url"]), user=USER, n=r["name"], c="2dd4bf" if i % 2 == 0 else "a78bfa"
        )
        for i, r in enumerate(best)
    ]
    return "\n".join(out) if out else '  <sub>No starred repositories yet.</sub>'


def tools_url(repos):
    counts = {}
    for r in repos:
        lang = r.get("language")
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    icons = []
    for lang in sorted(counts, key=lambda k: (-counts[k], k)):
        icon = LANG_ICONS.get(lang.lower())
        if icon and icon not in icons:
            icons.append(icon)
    for extra in ("git", "github", "linux", "vscode"):
        if extra not in icons:
            icons.append(extra)
    return "https://skillicons.dev/icons?i={}&theme=dark".format(",".join(icons[:12]))


def render_readme(repos, total):
    with open(TEMPLATE, encoding="utf-8") as f:
        text = f.read()
    text = (
        text.replace("{{TOTAL}}", str(total))
        .replace("{{STAR_BADGES}}", star_badges(repos))
        .replace("{{PROJECT_TABLE}}", project_table(repos))
        .replace("{{TOOLS}}", tools_url(repos))
    )
    if "{{" in text:
        raise SystemExit("Unknown placeholder near: " + text[text.find("{{"):][:40])
    with open(README, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load_html():
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "city-builder"})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
        with open(CACHE, "w", encoding="utf-8") as f:
            f.write(html)
        return html
    except Exception:
        with open(CACHE, encoding="utf-8") as f:
            return f.read()


def parse(html):
    """Return dict (week, day) -> (date, count)."""
    # GitHub names each cell component-{weekday}-{week}: first index is the row, second the week.
    counts = {}
    for m in re.finditer(
        r'for="contribution-day-component-(\d+)-(\d+)"[^>]*>([^<]*)</tool-tip>', html
    ):
        row, week, text = int(m.group(1)), int(m.group(2)), m.group(3)
        num = re.match(r"\s*(No|\d+)", text)
        counts[(week, row)] = 0 if (not num or num.group(1) == "No") else int(num.group(1))

    days = {}
    for tag in re.findall(r"<td[^>]*contribution-day-component-\d+-\d+[^>]*>", html):
        idx = re.search(r"contribution-day-component-(\d+)-(\d+)", tag)
        date = re.search(r'data-date="([\d-]+)"', tag)
        if not idx or not date:
            continue
        key = (int(idx.group(2)), int(idx.group(1)))
        days[key] = (date.group(1), counts.get(key, 0))
    return days


def shade(hex_color, factor):
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (max(0, min(255, int(c * factor))) for c in (r, g, b))
    return "#{:02x}{:02x}{:02x}".format(r, g, b)


PALETTE = {
    1: "#0f766e",
    2: "#14b8a6",
    3: "#22d3ee",
    4: "#a78bfa",
}
LOT = "#171e2b"


def face_window(px, py, h, t, u, w, wh, side):
    """Points of one small lit window on a tower face."""
    if side == "L":
        ax, ay, bx, by = px - TILE_W, py - h, TILE_W, TILE_H
    else:
        ax, ay, bx, by = px, py - h + TILE_H, TILE_W, -TILE_H

    def pt(uu, vv):
        return (ax + uu * bx, ay + uu * by + t * h + vv)

    x1, y1 = pt(u, 0)
    x2, y2 = pt(u + w, 0)
    x3, y3 = pt(u + w, wh)
    x4, y4 = pt(u, wh)
    return "{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}".format(
        x1, y1, x2, y2, x3, y3, x4, y4
    )


def level_of(count, top):
    if count <= 0:
        return 0
    ratio = count / float(top)
    return 1 if ratio < 0.25 else 2 if ratio < 0.5 else 3 if ratio < 0.8 else 4


def build(days):
    top = max([c for _, c in days.values()] or [1]) or 1
    parts = []
    towers = []
    for (week, day), (date, count) in days.items():
        towers.append((week, day, count))

    # painter's order: closest rows first drawn last
    towers.sort(key=lambda t: (t[0] + t[1], t[1]))

    max_h = 0.0
    bounds = [1e9, -1e9, 1e9, -1e9]  # min_x, max_x, min_y, max_y
    for week, day, count in towers:
        h = 1.5 if count == 0 else 7.0 + (MAX_H - 7.0) * (count / float(top)) ** 0.62
        max_h = max(max_h, h)
        px = (week - day) * TILE_W
        py = (week + day) * TILE_H
        bounds[0] = min(bounds[0], px - TILE_W)
        bounds[1] = max(bounds[1], px + TILE_W)
        bounds[2] = min(bounds[2], py - h - TILE_H)
        bounds[3] = max(bounds[3], py + TILE_H)
        lvl = level_of(count, top)
        base = LOT if lvl == 0 else PALETTE[lvl]
        top_c = shade(base, 1.0 if lvl == 0 else 1.45)
        left_c = shade(base, 0.86)
        right_c = shade(base, 0.58)

        top_p = "{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}".format(
            px, py - h - TILE_H,
            px + TILE_W, py - h,
            px, py - h + TILE_H,
            px - TILE_W, py - h,
        )
        left_p = "{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}".format(
            px - TILE_W, py - h,
            px, py - h + TILE_H,
            px, py + TILE_H,
            px - TILE_W, py,
        )
        right_p = "{:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f} {:.1f},{:.1f}".format(
            px, py - h + TILE_H,
            px + TILE_W, py - h,
            px + TILE_W, py,
            px, py + TILE_H,
        )

        if lvl > 0:
            # lit windows: seeded per day, so the file stays the same between runs
            if h > 18:
                rnd = random.Random(week * 13 + day * 7 + 1)
                for _ in range(3 if h > 55 else 2 if h > 34 else 1):
                    if rnd.random() < 0.22:
                        continue
                    pts = face_window(
                        px, py, h,
                        0.12 + rnd.random() * 0.6,
                        0.22 + rnd.random() * 0.26,
                        0.16 + rnd.random() * 0.1,
                        2.0 + rnd.random() * 1.2,
                        "L" if rnd.random() < 0.5 else "R",
                    )
                    parts.append(
                        '<polygon points="{}" fill="{}" class="win" style="animation-duration:{:.1f}s;animation-delay:{:.1f}s"/>'.format(
                            pts,
                            "#ffe9a8" if rnd.random() < 0.6 else "#a5f3fc",
                            5.5 + rnd.random() * 4.0,
                            -round(rnd.random() * 9.0, 1),
                        )
                    )
            parts.append(
                '<g><title>{}: {} contribution{}</title>'
                '<polygon points="{}" fill="{}"/>'
                '<polygon points="{}" fill="{}"/>'
                '<polygon points="{}" fill="{}" stroke="{}" stroke-opacity="0.55"/>'
                "</g>".format(
                    date, count, "" if count == 1 else "s",
                    left_p, left_c, right_p, right_c, top_p, top_c, shade(base, 2.0),
                )
            )
            if h > 42:
                # lit roof edge for the tall towers
                parts.append(
                    '<polygon points="{}" fill="none" stroke="#e6fffb" stroke-opacity="0.5" stroke-width="1"/>'.format(top_p)
                )
        else:
            parts.append(
                '<polygon points="{}" fill="{}" stroke="#22303f" stroke-width="0.7"/>'.format(top_p, top_c)
            )

    return parts, bounds


def ground(days, min_x, max_x, max_y):
    lines = []
    for week in range(53):
        for day in range(7):
            px = (week - day) * TILE_W
            py = (week + day) * TILE_H
            lines.append(
                "M{:.1f},{:.1f} L{:.1f},{:.1f} L{:.1f},{:.1f} L{:.1f},{:.1f} Z".format(
                    px, py - TILE_H, px + TILE_W, py, px, py + TILE_H, px - TILE_W, py
                )
            )
    return '<path d="{}" fill="none" stroke="#1b2735" stroke-width="0.6"/>'.format(" ".join(lines))


def svg(days):
    parts, bounds = build(days)
    min_x, max_x, min_y, max_y = bounds
    total = sum(c for _, c in days.values())
    pad = 22
    top = 104          # room for the neon sign
    vb_x = min_x - pad
    vb_y = min_y - pad - top
    vb_w = (max_x - min_x) + pad * 2
    vb_h = (max_y - min_y) + pad * 2 + top - 4
    m = 48             # sky is bigger than the frame, so the camera can move

    rnd = random.Random(7)
    stars = []
    for _ in range(110):
        sx = min_x - m + rnd.random() * (max_x - min_x + m * 2)
        sy = vb_y + 34 + rnd.random() * (min_y + (max_y - min_y) * 0.55 - vb_y - 34)
        r = rnd.choice([0.7, 0.9, 1.2, 1.6])
        o = round(0.10 + rnd.random() * 0.45, 2)
        tw = "" if rnd.random() < 0.5 else ' class="star" style="animation-delay:{:.1f}s"'.format(-round(rnd.random() * 6.0, 1))
        stars.append('<circle cx="{:.0f}" cy="{:.0f}" r="{}" fill="#cbd5e1" opacity="{}"{} />'.format(sx, sy, r, o, tw))

    sign_x = (min_x + max_x) / 2
    sign_y = vb_y + 66

    return """<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:.0f} {vy:.0f} {vw:.0f} {vh:.0f}" width="{vw:.0f}" height="{vh:.0f}" role="img" aria-label="Contribution city of {name}: {total} contributions as 3D towers">
<style>
  .rig {{ animation: drift 34s ease-in-out infinite; }}
  .stars {{ animation: sway 48s ease-in-out infinite; }}
  .win {{ opacity: 0.9; animation-name: wink; animation-iteration-count: infinite; animation-timing-function: ease-in-out; }}
  .star {{ animation: twinkle 6s ease-in-out infinite; }}
  .sign {{ animation: flicker 11s linear infinite; }}
  @keyframes drift {{
    0%, 100% {{ transform: translate(-6px, 1px); }}
    50% {{ transform: translate(6px, -3px); }}
  }}
  @keyframes sway {{
    0%, 100% {{ transform: translate(-14px, 0px); }}
    50% {{ transform: translate(14px, 2px); }}
  }}
  @keyframes wink {{
    0%, 34% {{ opacity: 0.92; }}
    40%, 48% {{ opacity: 0.10; }}
    54%, 70% {{ opacity: 0.92; }}
    76%, 82% {{ opacity: 0.20; }}
    88%, 100% {{ opacity: 0.92; }}
  }}
  @keyframes twinkle {{
    0%, 100% {{ opacity: 0.55; }}
    50% {{ opacity: 0.15; }}
  }}
  @keyframes flicker {{
    0%, 88% {{ opacity: 1; }}
    89% {{ opacity: 0.35; }}
    90% {{ opacity: 1; }}
    93% {{ opacity: 0.45; }}
    94%, 100% {{ opacity: 1; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    .rig, .stars, .win, .star, .sign {{ animation: none !important; }}
  }}
</style>
<defs>
  <clipPath id="frame"><rect x="{vx:.0f}" y="{vy:.0f}" width="{vw:.0f}" height="{vh:.0f}"/></clipPath>
  <filter id="neon" x="-40%" y="-200%" width="180%" height="500%">
    <feGaussianBlur stdDeviation="6"/>
  </filter>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#0a0f17"/>
    <stop offset="0.55" stop-color="#0d1117"/>
    <stop offset="1" stop-color="#121b26"/>
  </linearGradient>
  <radialGradient id="auroraA" cx="0.22" cy="0.05" r="0.55">
    <stop offset="0" stop-color="#2dd4bf" stop-opacity="0.30"/>
    <stop offset="1" stop-color="#2dd4bf" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="auroraB" cx="0.82" cy="0.02" r="0.5">
    <stop offset="0" stop-color="#a78bfa" stop-opacity="0.26"/>
    <stop offset="1" stop-color="#a78bfa" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="glow" cx="0.5" cy="1" r="0.75">
    <stop offset="0" stop-color="#14b8a6" stop-opacity="0.20"/>
    <stop offset="1" stop-color="#14b8a6" stop-opacity="0"/>
  </radialGradient>
</defs>
<g clip-path="url(#frame)">
<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh:.0f}" fill="url(#sky)"/>
<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh:.0f}" fill="url(#auroraA)"/>
<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh:.0f}" fill="url(#auroraB)"/>
<g class="stars">
{stars}
</g>
<rect x="{vx:.0f}" y="{vy:.0f}" width="{vw:.0f}" height="{vh:.0f}" fill="url(#glow)"/>
<g class="sign">
<text x="{sx:.0f}" y="{sy:.0f}" text-anchor="middle" font-family="'SFMono-Regular', Menlo, Consolas, monospace" font-size="40" font-weight="700" letter-spacing="11" fill="#22d3ee" opacity="0.9" filter="url(#neon)">RISHABH</text>
<text x="{sx:.0f}" y="{sy:.0f}" text-anchor="middle" font-family="'SFMono-Regular', Menlo, Consolas, monospace" font-size="40" font-weight="700" letter-spacing="11" fill="#ecfeff" stroke="#67e8f9" stroke-width="0.7">RISHABH</text>
</g>
<g class="rig">
{towers}
</g>
</g>
<text x="{tx:.0f}" y="{ty:.0f}" font-family="-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="15" font-weight="700" fill="#e2e8f0">{name} · contribution city</text>
<text x="{tx:.0f}" y="{ty2:.0f}" font-family="-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif" font-size="11" fill="#7d8fa3">One tower per day · taller tower = more commits · {total} contributions in the last year</text>
</svg>
""".format(
        vx=vb_x, vy=vb_y, vw=vb_w, vh=vb_h,
        bx=vb_x - m, by=vb_y - m, bw=vb_w + m * 2, bh=vb_h + m * 2,
        sx=sign_x, sy=sign_y,
        stars="\n".join(stars),
        towers="\n".join(parts),
        name=NAME,
        total=total,
        tx=vb_x + 22,
        ty=vb_y + vb_h - 34,
        ty2=vb_y + vb_h - 16,
    )


def main():
    days = parse(load_html())
    if not days:
        raise SystemExit("No contribution data found.")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg(days))
    total = sum(c for _, c in days.values())
    print("days:", len(days), "total:", total, "->", os.path.normpath(OUT))

    repos = repo_data()
    if not repos:
        print("GitHub data not available. README left unchanged.")
        return
    render_readme(repos, total)
    print("repos:", len(repos), "->", os.path.normpath(README))


if __name__ == "__main__":
    main()
