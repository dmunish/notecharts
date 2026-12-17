"""Write assets/logo.svg: the wordmark in assets/banner.svg, filled with
marbled bands that drift slowly through the letters.

The bands take RAMP's colours in order from the top, then back again, so
the ramp mirrors at each end instead of jumping from wine to cream.

    python scripts/make_logo.py

The bands repeat across the width, so shifting them by one width loops
without a seam. The motion is CSS inside the SVG, which GitHub keeps in an
<img>; scripts would be stripped.
"""

import base64
import math
import random
import re
from pathlib import Path

from notecharts import _cdp
from notecharts._browser import find_browser

RAMP = ["#faedbc", "#edb25a", "#e27949", "#c95242", "#72313b"]  # cream, amber, tangerine, brick, wine
SEED = 7
SECONDS = 60  # one width of drift
SWAY = 24  # px up and down, over a quarter of the drift
QUALITY = 0.88  # of the WebP the bands are drawn into
STEP = 40  # px between curve samples, smoothed between
OVERLAP = 32  # px the second copy of the bands covers the first's edge with

root = Path(__file__).resolve().parent.parent
source = (root / "assets" / "banner.svg").read_text()
width, height = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', source).groups())
letters = "".join(f'<path d="{d}"/>' for d in re.findall(r'<path d="([^"]+)"', source))
rng = random.Random(SEED)

# Whole waves across the width, so the field repeats; phases that shift with
# height bunch neighbouring bands up and spread them apart.
waves = [
    (k, amplitude, rng.uniform(0, 2 * math.pi), rng.uniform(-0.018, 0.018))
    for k, amplitude in [(1, 58), (2, 44), (3, 30), (5, 14), (7, 6)]
]


def band(y0):
    """The band's top edge as a smooth curve, closed below the banner."""
    pts = [(x, y0 + sum(a * math.sin(2 * math.pi * k * x / width + phase + tilt * y0) for k, a, phase, tilt in waves))
           for x in range(-2 * STEP, int(width) + 4 * STEP, STEP)]
    d = [f"M{pts[1][0]} {pts[1][1]:.1f}"]
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):  # Catmull-Rom as cubics
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{c1[0]:.0f} {c1[1]:.1f} {c2[0]:.0f} {c2[1]:.1f} {p2[0]} {p2[1]:.1f}")
    return "".join(d) + f"V{height + 200:.0f}H{pts[1][0]}Z"


# Painted top to bottom, each band covering everything below its edge.
order = RAMP + RAMP[-2:0:-1]
bands, y = [], -200.0
while y < height + 150:
    bands.append(f'<path fill="{order[len(bands) % len(order)]}" d="{band(y)}"/>')
    y += rng.uniform(6, 22)

# Moving vector bands are redrawn on every frame of an <img> (20 fps on a
# laptop), so they are drawn once into a WebP that the animation slides
# (60 fps). The letters are a mask: Chromium doesn't antialias a clipPath.
top, tall, wide = -SWAY, height + 2 * SWAY, width + OVERLAP
tile = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide:g}" height="{round(tall)}" '
        f'viewBox="0 {top} {wide:g} {tall:g}" preserveAspectRatio="none">'
        f'<rect y="{top}" width="{wide:g}" height="{tall:g}" fill="{RAMP[0]}"/>{"".join(bands)}</svg>')
page = f"""<script>
const image = new Image();
image.onload = () => {{
  const canvas = Object.assign(document.createElement('canvas'), {{width: {wide:g}, height: {round(tall)}}});
  canvas.getContext('2d').drawImage(image, 0, 0);
  window.webp = canvas.toDataURL('image/webp', {QUALITY});
}};
image.src = 'data:image/svg+xml;base64,{base64.b64encode(tile.encode()).decode()}';
</script>"""


def draw(browser):
    with browser.tab(page) as session:
        return browser.evaluate(session, "window.webp")


svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" viewBox="0 0 {width:g} {height:g}">
<style>
.drift{{animation:drift {SECONDS}s linear infinite}}
.sway{{animation:sway {SECONDS / 4:g}s ease-in-out infinite alternate}}
@keyframes drift{{to{{transform:translateX(-{width:g}px)}}}}
@keyframes sway{{from{{transform:translateY(-{SWAY}px)}}to{{transform:translateY({SWAY}px)}}}}
@media (prefers-reduced-motion:reduce){{.drift,.sway{{animation:none}}}}
</style>
<mask id="letters" maskUnits="userSpaceOnUse" x="0" y="0" width="{width:g}" height="{height:g}"><g fill="#fff">{letters}</g></mask>
<g mask="url(#letters)"><g class="sway"><g class="drift">
<image id="bands" y="{top}" width="{wide:g}" height="{tall:g}" preserveAspectRatio="none" href="{_cdp.with_browser(find_browser, draw)}"/>
<use href="#bands" x="{width:g}"/>
</g></g></g>
</svg>
"""
(root / "assets" / "logo.svg").write_text(svg, newline="\n")
print(f"assets/logo.svg: {len(bands)} bands, {len(svg) / 1024:.0f} KB")
