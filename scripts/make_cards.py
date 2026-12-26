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


def heading(words, size=84, **place):
    style = {"color": WHITE, "fontFamily": "'Google Sans'", "fontWeight": 700, "fontSize": size, "lineHeight": size}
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


def behind(svg, shapes):
    """The shapes just above the background, under everything else."""
    return re.sub(r"(<rect .*\n)", lambda background: f"{background[0]}{shapes}\n", svg, count=1)


def save(name, svg, css):
    css = f"@media (prefers-reduced-motion: no-preference) {{{css}}}"
    path = out / f"{name}.svg"
    path.write_text(svg.replace("</svg>", f"<style>{css}</style></svg>"), encoding="utf-8")
    print(f"assets/cards/{name}.svg: {path.stat().st_size / 1024:.0f} KB")


def vignette(x, y, stops):
    """The background's colour round a corner, behind the words, clearing towards the far side."""
    return cover({"type": "radial", "x": x, "y": y, "r": 900, "global": True}, stops)


def picture(options, width, height, scale):
    """A chart as one picture, drawn finer than needed and shrunk to scale pixels to one."""
    chart = Chart({"animation": False, **options}, theme="echarts", width=width, height=height, renderer="canvas", pixel_ratio=4)
    image = Image.open(BytesIO(chart.to_image("png"))).convert("RGB")
    return image.resize((round(width * scale), round(height * scale)), Image.LANCZOS)


def moving(image, x, y, width, height, **save_as):
    """An SVG image of class "moving", with the picture inside."""
    file = BytesIO()
    image.save(file, **save_as)
    data = b64encode(file.getvalue()).decode()
    return f'<image class="moving" x="{x}" y="{y}" width="{width}" height="{height}" href="data:image/{save_as["format"].lower()};base64,{data}"/>'


def rendering():
    """A sunflower's spirals turning and growing out of the corner behind the words."""
    x0, y0, inner, outer = -60, -70, 290, 1050
    # Every ring has the same few points, turned from the last by the golden ratio of
    # the space between them: the spirals of a sunflower, but alike after one step.
    arms, golden, grow = 40, (5**.5 - 1) / 2, 1.0057
    step = 360 / arms
    # Nine rings larger and turned by as much as nine rings are, every point is on another.
    rings = 9
    # The points are holes in one picture that moves over colours that don't: points that
    # took their colours along would all change them as the loop starts again. The
    # picture reaches past the card, to cover it all the way.
    left, above, width, height = 10, 70, 690, 800
    points = []
    for k in range(math.ceil(math.log(outer / inner, grow))):
        r = inner * grow**k
        for arm in range(-1, arms // 4 + 2):
            a = math.radians(step * (arm + k * golden % 1))
            points.append({"value": [round(x0 + r * math.cos(a), 1), round(y0 + r * math.sin(a), 1)], "symbolSize": round(r / 58, 2)})
    axis = {"show": False, "type": "value"}
    holes = picture({
        "backgroundColor": WHITE,
        "grid": {"left": 0, "top": 0, "right": 0, "bottom": 0},
        "xAxis": {**axis, "min": -left, "max": width - left},
        "yAxis": {**axis, "min": -above, "max": height - above, "inverse": True},
        "series": {"type": "scatter", "clip": False, "itemStyle": {"color": "#000", "opacity": 1}, "data": points},
    }, width, height, 1.6)
    sheet = Image.new("RGB", holes.size, INK)
    sheet.putalpha(holes.convert("L").point(lambda level: round(level / 17) * 17))  # 16 levels halve the file
    sheet = moving(sheet, -left, -above, width, height, format="WEBP", lossless=True, exact=True, method=6)

    colors = [((inner + (outer - inner) * k / 12) / outer, ramp(.94 - .5 * (k / 12)**1.2)) for k in range(13)]
    stops = "".join(f'<stop offset="{at:.3f}" stop-color="{color}"/>' for at, color in colors)
    svg = draw(INK, graphic=[vignette(x0, y0, [(0, 1), (.36, 1), (.56, .72), (.72, 0)])],
        title=[heading("Fast\nrendering", top=38), detail("Draw a million points in\none interactive chart", top=226)])
    save("rendering", behind(svg, f"""<radialGradient id="ramp" gradientUnits="userSpaceOnUse" cx="{x0}" cy="{y0}" r="{outer}">{stops}</radialGradient>
<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#ramp)"/>
{sheet}"""), f"""
        .moving {{ transform-origin: {x0}px {y0}px; animation: grow 1s linear infinite }}
        @keyframes grow {{ to {{ transform: rotate({rings * golden % 1 * step:.3f}deg) scale({grow**rings:.4f}) }} }}""")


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
        title=[heading("Automatic\ncompression", size=65, left=WIDTH / 2, textAlign="center", top=56), detail("Data takes 2–50× less\nspace in notebooks", right=True, bottom=38)])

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
    beams = moving(picture({"backgroundColor": INK, "graphic": graphic}, width, height, 1.25),
                   -left, 0, width, height, format="JPEG", quality=82, subsampling=0, optimize=True)
    svg = draw(INK, graphic=[vignette(x0, y0, [(0, 1), (.5, 1), (.66, .55), (.82, 0)])],
        title=[heading("Designed\nlooks", right=True, bottom=126), detail("Built-in templates,\npalettes and themes", right=True, bottom=38)])
    save("looks", behind(svg, beams), f"""
        .moving {{ transform-origin: {x0}px {y0}px; animation: turn 2.5s linear infinite }}
        @keyframes turn {{ to {{ transform: rotate({beam}deg) }} }}""")


if __name__ == "__main__":
    out.mkdir(exist_ok=True)
    rendering()
    compression()
    looks()
