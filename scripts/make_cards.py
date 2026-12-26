"""Write assets/cards/*.svg: the README's three cards, drawn with notecharts and
moved with CSS.

    python scripts/make_cards.py
"""

import math
import re
from pathlib import Path

from brand import LIGHT, RAMP, WHITE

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


def rendering():
    """A sunflower's seeds, streaming out from its middle."""
    x0, y0, gap, reach = 392, 490, 8.8, 430
    golden = math.pi * (3 - math.sqrt(5))
    # Each seed moves to the place of the one 34 later, which is almost straight
    # outwards. All of them are then where others began, so the loop has no jump.
    step = 34
    turn = math.degrees(math.remainder(step * golden, 2 * math.pi))

    def seed(i):
        r = gap * math.sqrt(max(i, 0))
        size = 1 + 5.2 * min(r / reach, 1)**.75 if i > 0 else 0
        return x0 + r * math.cos(i * golden), y0 + r * math.sin(i * golden), size

    moves = [(i, seed(i), seed(i + step)) for i in range(1 - step, 6000)]
    moves = [m for m in moves if any(-9 < x < WIDTH + 9 and 270 < y < HEIGHT + 9 for x, y, _ in m[1:])]
    axis = {"show": False, "type": "value", "min": 0}
    svg = draw(INK,
        title=[heading("Fast\nrendering", top=38), detail("Draw a million points in\none interactive chart", top=226)],
        graphic=[cover({"type": "linear", "x": 0, "y": 0, "x2": 0, "y2": 1}, [(0, 1), (.43, 1), (.6, 0)])],
        grid={"left": 0, "top": 0, "right": 0, "bottom": 0},
        xAxis={**axis, "max": WIDTH}, yAxis={**axis, "max": HEIGHT, "inverse": True},
        series={"type": "scatter", "clip": False, "itemStyle": {"opacity": 1},
                "data": [{"value": [round(x, 1), round(y, 1)], "symbolSize": round(2 * r, 2)} for _, _, (x, y, r) in moves]})

    svg, shapes = cut(svg, r"path .*matrix\(")
    dots, ring = "", 0
    for shape, (i, start, end) in zip(shapes, moves, strict=True):
        r, _, _, _, x, y = re.search(r"matrix\((.*?)\)", shape)[1].split(",")
        color = ramp(.93 - .43 * min(math.dist(end[:2], (x0, y0)) / reach, 1)**.8)
        dot = f'<circle fill="{color}" cx="{x}" cy="{y}" r="{r}"'
        if i < 40:  # near the middle each seed goes its own way
            move = f"translate({start[0] - end[0]:.1f}px,{start[1] - end[1]:.1f}px) scale({start[2] / end[2]:.2f})"
            late = "" if start[2] else ";animation-timing-function:cubic-bezier(.8,0,1,.7)"
            dots += f'{dot} class="seed" style="--from:{move}{late}"/>'
            continue
        # Further out a ring moves as one, no wider than keeps its seeds within half a pixel:
        # 1,200 movements ran at 20 frames a second, and these 125 at 60.
        if i > ring:
            dots += "</g>" if ring else ""
            middle, ring = i + i**1.5 / 380, i + i**1.5 / 190
            dots += f'<g class="ring" style="--from:rotate({-turn:.2f}deg) scale({math.sqrt(middle / (middle + step)):.4f})">'
        dots += f"{dot}/>"
    save("rendering", svg.replace("@@", f"{dots}</g>"), f"""
        .seed {{ transform-box: fill-box; transform-origin: center }}
        .ring {{ transform-origin: {x0}px {y0}px }}
        .seed, .ring {{ animation: out 5s linear infinite }}
        @keyframes out {{ from {{ transform: var(--from) }} }}""")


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
    x0, y0, reach, beam, steps = WIDTH + 60, 790, 1300, 11.25, 60

    def edge(degrees):
        a = math.radians(degrees)
        return [round(x0 - reach * math.cos(a), 1), round(y0 - reach * math.sin(a), 1)]

    graphic = []
    for first in range(-1, 9):
        for k in range(steps):  # from the bright edge up, each a little under the next so no seams show
            start, end = first * beam + beam * k / steps, (first + 1) * beam
            graphic.append(polygon([[x0, y0], edge(start), edge(min(start + 3 * beam / steps, end))],
                                   ramp((1 - k / (steps - 1))**1.5)))
    svg = draw(INK,
        title=[heading("Designed\nlooks", right=True, bottom=126), detail("Built-in templates,\npalettes and themes", right=True, bottom=38)],
        graphic=[*graphic, cover({"type": "radial", "x": x0, "y": y0, "r": 900, "global": True}, [(0, 1), (.5, 1), (.66, .55), (.82, 0)])])
    svg, shapes = cut(svg, "polygon")
    save("looks", svg.replace("@@", f'<g class="beams">{"".join(shapes)}</g>'), f"""
        .beams {{ transform-origin: {x0}px {y0}px; animation: turn 9s linear infinite }}
        @keyframes turn {{ to {{ transform: rotate({beam}deg) }} }}""")


if __name__ == "__main__":
    out.mkdir(exist_ok=True)
    rendering()
    compression()
    looks()
