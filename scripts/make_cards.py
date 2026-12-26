"""Write assets/cards/*.svg: the README's three cards, drawn with notecharts and
moved with CSS.

    python scripts/make_cards.py
"""

import math
import re
from base64 import b64encode
from io import BytesIO
from pathlib import Path

from brand import LIGHT, RAMP, WHITE
from PIL import Image

from notecharts import Chart

WIDTH, HEIGHT, MARGIN = 600, 720, 44
INK, BLUE, TEAL = LIGHT["text"], LIGHT["blue"], LIGHT["teal"]

out = Path(__file__).resolve().parent.parent / "assets" / "cards"


def rgb(color):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def ramp(t):
    t *= len(RAMP) - 1
    i = min(int(t), len(RAMP) - 2)
    return "#" + "".join(f"{round(a + (b - a) * (t - i)):02x}" for a, b in zip(rgb(RAMP[i]), rgb(RAMP[i + 1])))


def ink(alpha):
    return f"rgba({','.join(map(str, rgb(INK)))},{alpha})"


def smooth(t):
    t = min(max(t, 0), 1)
    return t**3 * (t * (6 * t - 15) + 10)


def text(words, right=False, **place):
    side = {"left": WIDTH - MARGIN, "textAlign": "right"} if right else {"left": MARGIN}
    return {"text": words, "padding": 0, **side, **place}


def heading(words, **place):
    style = {"color": WHITE, "fontFamily": "'Google Sans'", "fontWeight": 700, "fontSize": 84, "lineHeight": 84}
    return {**text(words, **place), "textStyle": style}


def detail(words, **place):
    style = {"color": WHITE, "fontFamily": "'Google Sans'", "fontWeight": 500, "fontSize": 30, "lineHeight": 38}
    return {**text(words, **place), "textStyle": style}


def polygon(points, fill):
    return {"type": "polygon", "shape": {"points": points}, "style": {"fill": fill}}


def cover(gradient, stops):
    """A sheet of the background's colour over the picture, clear where stops say so."""
    colors = [{"offset": offset, "color": ink(alpha)} for offset, alpha in stops]
    return {"type": "rect", "z": 5, "shape": {"width": WIDTH, "height": HEIGHT},
            "style": {"fill": {**gradient, "colorStops": colors}}}


def draw(background, **options):
    chart = Chart({"animation": False, "backgroundColor": background, **options},
                  theme="echarts", width=WIDTH, height=HEIGHT, renderer="svg")
    return re.sub(r"<style ><!\[CDATA\[.*?</style>", "", chart.to_image("svg").decode(), flags=re.S)  # hover rules


def cut(svg, kind):
    """The SVG with @@ in place of its first run of one kind of shape, a line each, and those lines."""
    shapes = re.search(rf"(^<{kind}.*\n)+", svg, re.M)[0]
    return svg.replace(shapes, "@@\n"), shapes.splitlines()


def save(name, svg, css):
    css = f"@media (prefers-reduced-motion: no-preference) {{{css}}}"
    path = out / f"{name}.svg"
    path.write_text(svg.replace("</svg>", f"<style>{css}</style></svg>"), encoding="utf-8")
    print(f"assets/cards/{name}.svg: {path.stat().st_size / 1024:.0f} KB")


def vignette(x, y):
    """The background's colour round a corner, behind the words, clearing towards the far side."""
    return cover({"type": "radial", "x": x, "y": y, "r": 900, "global": True}, [(0, 1), (.5, 1), (.66, .55), (.82, 0)])


def rendering():
    """Points streaming out from the corner behind the words."""
    x0, y0, arms = -60, -70, 200
    # Each ring is the last one, larger and turned by 2/5 of the space between its
    # points. The fifth is straight behind the first, so growing the whole field by
    # five rings puts every point on another: one movement, and a loop with no jump.
    ring = 1 + .9 * 2 * math.pi / arms
    grow = ring**5
    points = []
    for k in range(math.ceil(math.log(1050 / 380, ring))):
        r = 380 * ring**k
        for arm in range(arms // 4 + 1):
            a = 2 * math.pi * (arm + k * .4 % 1) / arms
            x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
            if -9 < x < WIDTH + 9 and -9 < y < HEIGHT + 9:
                points.append({"value": [round(x, 1), round(y, 1)], "symbolSize": round(r / 58, 2),
                               "itemStyle": {"color": ramp(.94 - .5 * a / (math.pi / 2)), "opacity": 1}})
    axis = {"show": False, "type": "value", "min": 0}
    svg = draw(INK,
        title=[heading("Fast\nrendering", top=38), detail("Draw a million points in\none interactive chart", top=226)],
        graphic=[vignette(x0, y0)],
        grid={"left": 0, "top": 0, "right": 0, "bottom": 0},
        xAxis={**axis, "max": WIDTH}, yAxis={**axis, "max": HEIGHT, "inverse": True},
        series={"type": "scatter", "clip": False, "data": points})
    svg, shapes = cut(svg, r"path .*matrix\(")
    dots = ""  # as circles, which browsers draw many times faster than paths
    for shape in shapes:
        r, _, _, _, x, y = re.search(r"matrix\((.*?)\)", shape)[1].split(",")
        dots += f'<circle cx="{x}" cy="{y}" r="{r}" fill="{re.search("fill=.(#[0-9a-f]+)", shape)[1]}"/>'
    # Growth is faster the further out a point is, so a steady scale would slow down at each loop.
    start, end = math.log(grow) / (grow - 1), grow * math.log(grow) / (grow - 1)
    save("rendering", svg.replace("@@", f'<g class="field">{dots}</g>'), f"""
        .field {{ transform-origin: {x0}px {y0}px; animation: grow 1.6s cubic-bezier(.333,{start / 3:.3f},.667,{1 - end / 3:.3f}) infinite }}
        @keyframes grow {{ to {{ transform: scale({grow:.4f}) }} }}""")


def compression():
    """Lines squeezed into a bundle, and packets that shrink as they run along them."""
    lines = 11
    graphic = []
    for i in range(lines):
        top, bottom = [], []
        for x in range(-6, WIDTH + 7, 6):
            scale = 1 - .76 * smooth((x - 110) / 360)
            wave = 20 * math.sin((x - 60) / 150) * smooth(x / 200) * (1 - smooth((x - 330) / 200))
            y = 404 + (i - (lines - 1) / 2) * 31 * scale + wave
            top.append([x, round(y - 8.5 * scale, 1)])
            bottom.append([x, round(y + 8.5 * scale, 1)])
        graphic.append(polygon(top + bottom[::-1], WHITE))
    svg = draw(BLUE, graphic=graphic,
        title=[heading("Automatic\ncompression", top=38), detail("Data takes 2–50× less\nspace in your notebook", right=True, bottom=38)])

    svg, shapes = cut(svg, "polygon")
    clips = body = ""
    for i, shape in enumerate(shapes):
        line = re.match('<polygon points=".*?"', shape)[0]
        clips += f'<clipPath id="line{i}">{line}/></clipPath>'
        delays = (-5 * (i * .618 % 1 + half) for half in (0, .5))
        packets = "".join(f'<rect class="packet" x="-160" width="150" height="{HEIGHT}" style="animation-delay:{d:.2f}s"/>' for d in delays)
        body += f'{line} fill="{WHITE}"/><g clip-path="url(#line{i})" fill="{TEAL}">{packets}</g>'
    save("compression", svg.replace("@@", f"<defs>{clips}</defs>{body}"), f"""
        .packet {{ transform-origin: -160px 0; animation: run 5s linear infinite }}
        @keyframes run {{ to {{ transform: translateX({WIDTH + 160}px) scaleX(.24) }} }}""")


def looks():
    """The brand's ramp as beams of light, turning about the corner behind the words."""
    x0, y0, reach, beam, steps = WIDTH + 60, HEIGHT + 70, 1300, 11.25, 60
    # One picture of the beams turns: as 600 shapes they ran at 8 frames a second
    # where it runs at 60. It reaches past the card, to cover it at every angle.
    left, below = 150, 140

    def edge(degrees):
        a = math.radians(degrees)
        return [left + x0 - reach * math.cos(a), y0 - reach * math.sin(a)]

    graphic = []
    for first in range(-1, 9):
        for k in range(steps):  # from the bright edge up, each a little under the next so no seams show
            start, end = first * beam + beam * k / steps, (first + 1) * beam
            graphic.append(polygon([[left + x0, y0], edge(start), edge(min(start + 3 * beam / steps, end))],
                                   ramp((1 - k / (steps - 1))**1.5)))
    width, height = left + WIDTH, HEIGHT + below
    beams = Chart({"animation": False, "backgroundColor": INK, "graphic": graphic},
                  theme="echarts", width=width, height=height, renderer="canvas", pixel_ratio=4)
    file = BytesIO()
    picture = Image.open(BytesIO(beams.to_image("png"))).convert("RGB")
    picture.resize((round(width * 1.25), round(height * 1.25)), Image.LANCZOS).save(file, "JPEG", quality=82, subsampling=0, optimize=True)
    image = f'<image class="beams" x="{-left}" y="0" width="{width}" height="{height}" href="data:image/jpeg;base64,{b64encode(file.getvalue()).decode()}"/>'

    svg = draw(INK, graphic=[vignette(x0, y0)],
        title=[heading("Designed\nlooks", right=True, bottom=126), detail("Built-in templates,\npalettes and themes", right=True, bottom=38)])
    save("looks", re.sub(r"(<rect .*\n)", rf"\1{image}\n", svg, count=1), f"""
        .beams {{ transform-origin: {x0}px {y0}px; animation: turn 2.5s linear infinite }}
        @keyframes turn {{ to {{ transform: rotate({beam}deg) }} }}""")


if __name__ == "__main__":
    out.mkdir(exist_ok=True)
    rendering()
    compression()
    looks()
