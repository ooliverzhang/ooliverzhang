#!/usr/bin/env python3
"""Neofetch-style GitHub profile SVG. Regenerates dark.svg / light.svg.

Stats come from the GitHub API (uses GITHUB_TOKEN if set, works without).
Left side is ASCII art converted from tiara.png by pixel darkness.
Edit INFO below to change the right-hand lines; {repos} {stars}
{followers} {following} {uptime} are filled in automatically.
"""
import json
import os
import urllib.request
from datetime import date
from xml.sax.saxutils import escape

from PIL import Image

USER = "ooliverzhang"
INFO = [
    ("OS", "Student / Builder"),
    ("Host", "ASUS TUF Gaming"),
    ("Uptime", "{uptime} on GitHub"),
    ("Kernel", "The Show Must Go On!"),
    ("Shell", "vibe coding"),
    ("Languages", "TypeScript, PHP, C++"),
    ("Repos", "{repos} public"),
    ("Stars", "{stars}"),
    ("Followers", "{followers}"),
    ("Following", "{following}"),
    ("Blog", "ooliver.cn"),
    ("Now", "LLM electronic pet, Myriad"),
    ("Music", "David Tao, Queen"),
    ("Teams", "Real Madrid, Team Spirit"),
    ("Muse", "t1ara@muse.ai"),
]
RAMP = " .:-=+*#%@"
ART_W = 64


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json",
                 **({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}
                    if os.environ.get("GITHUB_TOKEN") else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def stats():
    try:
        u = api(f"/users/{USER}")
        repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
        joined = date.fromisoformat(u["created_at"][:10])
        days = (date.today() - joined).days
        return {
            "repos": u["public_repos"],
            "stars": sum(r["stargazers_count"] for r in repos if not r["fork"]),
            "followers": u["followers"],
            "following": u["following"],
            "uptime": f"{days // 365} yr {days % 365 // 30} mo" if days >= 365
                      else f"{days // 30} mo",
        }
    except Exception as e:  # keep last-known numbers rather than fail the run
        print("stats fallback:", e)
        return {"repos": 5, "stars": 19, "followers": 3,
                "following": 5, "uptime": "1 yr 4 mo"}


def ascii_art(path="tiara.png", width=ART_W, dark=True):
    """Colored ASCII: brightness picks the glyph, original color tints it.

    On the dark card bright pixels get dense glyphs; on the light card
    dark pixels do, so the portrait reads the same way in both themes.
    Returns rows of (char, hexcolor) cells.
    """
    from PIL import ImageEnhance, ImageFilter
    img = Image.open(path).convert("RGB")
    w, h = img.size
    img = img.crop((int(w * .02), int(h * .06), int(w * .98), int(h * .99)))
    rows = int(width * img.size[1] / img.size[0] * 0.62)
    img = img.resize((width, rows), Image.LANCZOS)
    img = ImageEnhance.Contrast(img).enhance(1.25)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=180))
    px = img.load()
    out = []
    for y in range(rows):
        row = []
        for x in range(width):
            r, g, b = px[x, y]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
            t = (lum if dark else 1 - lum) ** 0.7
            ch = RAMP[min(len(RAMP) - 1, int(t * len(RAMP)))]
            if lum < 0.06:
                ch = " "  # black photo background -> empty
            if dark:  # lift dark hair off the dark background
                r, g, b = (min(255, int(c * 1.25) + 25) for c in (r, g, b))
            row.append((ch, f"#{r:02x}{g:02x}{b:02x}"))
        out.append(row)
    # trim fully-empty border rows/columns so the art aligns with the text
    while out and all(c == " " for c, _ in out[0]):
        out.pop(0)
    while out and all(c == " " for c, _ in out[-1]):
        out.pop()
    if out:
        left = min(next(i for i, (c, _) in enumerate(r) if c != " ")
                   for r in out if any(c != " " for c, _ in r))
        right = max(len(r) - next(i for i, (c, _) in enumerate(reversed(r))
                                  if c != " ")
                    for r in out if any(c != " " for c, _ in r))
        out = [r[left:right] for r in out]
    return out


def render(art, lines, dark):
    bg, fg, accent, dim = (("#0d1117", "#c9d1d9", "#79c0ff", "#8b949e") if dark
                           else ("#ffffff", "#24292f", "#0969da", "#57606a"))
    fs, lh, pad = 13, 16.5, 24
    alh = (len(lines) + 2) * lh / len(art)  # art height = text height
    afs = alh * 0.81
    art_w = max(len(r) for r in art) * afs * 0.6
    x2 = pad + art_w + 36
    width = int(x2 + 52 * fs * 0.6 + pad)
    height = int(max(len(art) * alh, (len(lines) + 2) * lh) + pad * 2)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
           f'height="{height}" viewBox="0 0 {width} {height}">',
           f'<rect width="100%" height="100%" rx="12" fill="{bg}"/>',
           f'<style>text{{font-family:"DejaVu Sans Mono",Consolas,monospace;'
           f'white-space:pre}}</style>']
    for i, row in enumerate(art):
        spans, cur, buf = [], None, ""
        for ch, color in row:
            if color != cur and buf:
                spans.append(f'<tspan fill="{cur}">{escape(buf)}</tspan>')
                buf = ""
            cur, buf = color, buf + ch
        if buf:
            spans.append(f'<tspan fill="{cur}">{escape(buf)}</tspan>')
        out.append(f'<text x="{pad}" y="{pad + (i + 1) * alh:.0f}" '
                   f'font-size="{afs}">{"".join(spans)}</text>')
    title = f"{USER}@github"
    out.append(f'<text x="{x2:.0f}" y="{pad + lh:.0f}" fill="{accent}" '
               f'font-size="{fs}" font-weight="bold">{title}</text>')
    out.append(f'<text x="{x2:.0f}" y="{pad + 2 * lh:.0f}" '
               f'font-size="{fs}" fill="{dim}">{"-" * len(title)}</text>')
    for i, (k, v) in enumerate(lines):
        y = pad + (i + 3) * lh
        out.append(f'<text x="{x2:.0f}" y="{y:.0f}" font-size="{fs}">'
                   f'<tspan fill="{accent}" font-weight="bold">{escape(k)}</tspan>'
                   f'<tspan fill="{fg}">: {escape(v)}</tspan></text>')
    out.append("</svg>")
    return "\n".join(out)


def main():
    s = stats()
    lines = [(k, v.format(**s)) for k, v in INFO]
    for name, dark in (("dark.svg", True), ("light.svg", False)):
        with open(name, "w") as f:
            f.write(render(ascii_art(dark=dark), lines, dark))
        print("wrote", name)


if __name__ == "__main__":
    main()
