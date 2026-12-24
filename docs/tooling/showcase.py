"""Draw the landing page's charts, and every recipe as an example of the Showcase.

The hero is the quickstart's chart, drawn in every look; the gallery comes from the skill's recipes, which
tests/test_skill.py keeps running.

Writes generated/showcase.json: {hero: {code, looks: {look: {chart, dark?}}, options}, gallery: [{title, code,
kind, lines, height, chart, playground}]}, generated/showcase-index.json: [{id, title, kind}], and for each recipe
generated/examples/<id>.json (its /examples page) and public/nc/thumbs/<id>.avif.
"""

import ast
import io
import json
import re
import sys
from pathlib import Path

from notecharts.themes import THEMES
from snippets import DARK, DOCS, drawn, share, site_height

RECIPES = DOCS.parent / 'skills' / 'notecharts' / 'references' / 'recipes.md'
SHOWN = ['Traffic in layers', 'Neon donut', 'Seats in parliament', 'Hours of daylight', 'Fuel economy ridges',
         'Where the money goes']
LOOKS = ['editorial', 'light', 'academic', 'ink', 'studio', 'echarts']
OUT = DOCS / 'generated' / 'showcase.json'
INDEX = DOCS / 'generated' / 'showcase-index.json'
EXAMPLES = DOCS / 'generated' / 'examples'
THUMB_SIZE = (1600, 1200)
THUMBS = DOCS / 'public' / 'nc' / 'thumbs'
BROWSER = {'numpy', 'pandas', 'notecharts', *sys.stdlib_module_names}  # what the playground's Python can import
LONGEST = 200_000  # characters of to_python() or to_js() a page carries; longer is shown after a run

# The quickstart's finished chart (content/docs/quickstart.mdx), minus the axis name, so the call stays short.
HERO = '''import pandas as pd
from notecharts import line

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/seattle-weather.csv"
weather = pd.read_csv(url, parse_dates=["date"])
monthly = (weather.resample("MS", on="date")[["temp_max", "temp_min"]]
           .mean().round(1).reset_index())

line(monthly, x="date", y={"High": "temp_max", "Low": "temp_min"},
     title="Seattle, monthly mean temperature", theme="editorial")'''


def blocks() -> dict[str, str]:
    """Each recipe's first Python block, by its heading; the setup block under 'Setup'."""
    text = RECIPES.read_text(encoding='utf-8')
    found = {}
    for part in re.split(r'^## ', text, flags=re.M)[1:]:
        title = part.split('\n', 1)[0].strip()
        if code := re.search(r'```python\n(.*?)```', part, re.S):
            found[title] = code[1]
    return found


def run(code: str, setup: str = ''):
    """The value of *code*'s last statement, the chart, after running everything before it."""
    namespace: dict = {'__name__': '__main__'}
    exec(setup, namespace)
    tree = ast.parse(code)
    last = tree.body.pop()
    exec(compile(tree, '<recipe>', 'exec'), namespace)
    return eval(compile(ast.Expression(last.value), '<recipe>', 'eval'), namespace)


def hero() -> dict:
    chart = run(HERO)
    looks = {}
    for look in LOOKS:
        shown = chart.with_options(theme=look)
        looks[look] = {'chart': drawn(shown)} | ({'dark': drawn(shown.with_options(theme=DARK[look]))}
                                                 if look in DARK else {})
    return {'code': HERO, 'looks': looks, 'options': str(chart.to_python()), 'playground': share(HERO)}


def slug(title: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', title.lower().replace("'", '')).strip('-')


def missing(code: str) -> list[str]:
    """The packages *code* imports that the playground doesn't have."""
    roots = {name.split('.')[0] for node in ast.walk(ast.parse(code))
             if isinstance(node, (ast.Import, ast.ImportFrom))
             for name in ([node.module] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names])}
    return sorted(roots - BROWSER)


def page_code(body: str, setup: str) -> tuple[str, str]:
    """A recipe's body and the whole code its page opens with. A recipe that records a video ends by showing its
    chart: the page draws that and leaves saving out."""
    body = re.sub(r'^\w+\.save\(.*\n', '', body, flags=re.M)
    return body, setup + '\n' + body


def thumbnail(chart) -> bytes:
    """The chart at twice its size, fitted on a canvas of the same size for every recipe and its own background colour."""
    from PIL import Image
    picture = Image.open(io.BytesIO(bytes(chart.with_options(pixel_ratio=2).to_image()))).convert('RGB')
    canvas = Image.new('RGB', THUMB_SIZE, picture.getpixel((0, 0)))
    picture.thumbnail(THUMB_SIZE, Image.LANCZOS)
    canvas.paste(picture, ((THUMB_SIZE[0] - picture.width) // 2, (THUMB_SIZE[1] - picture.height) // 2))
    out = io.BytesIO()
    canvas.save(out, 'AVIF', quality=60)
    return out.getvalue()


def pages() -> list[dict]:
    """Write each recipe's example page data and thumbnail, and list them in the recipes' order."""
    recipes = blocks()
    setup = recipes.pop('Setup')
    THUMBS.mkdir(parents=True, exist_ok=True)
    listed = []
    for title, body in recipes.items():
        body, code = page_code(body, setup)
        name = slug(title)
        if (EXAMPLES / f'{name}.json').exists():
            raise SystemExit(f'recipes.md: "{title}" has the id of an example file, {name}')
        chart = run(body, setup)
        # A real picture, unlike the examples' exports; one the build's browser can't draw leaves a bare card.
        try:
            (THUMBS / f'{name}.avif').write_bytes(thumbnail(chart))
        except RuntimeError as error:
            print(f'  warning: {name}: no thumbnail: {error}', file=sys.stderr)
        texts = {'options': str(chart.to_python()), 'js': str(chart.to_js())}
        shown = {'id': name, 'title': title, 'code': code, 'guide': '/showcase', 'chart': drawn(chart),
                 'theme': chart.theme if isinstance(chart.theme, str) else None, 'renderer': chart.renderer,
                 'looks': list(THEMES), 'missing': missing(code),
                 **{key: text for key, text in texts.items() if len(text) <= LONGEST}}
        (EXAMPLES / f'{name}.json').write_text(json.dumps(shown), encoding='utf-8')
        listed.append({'id': name, 'title': title, 'thumb': (THUMBS / f'{name}.avif').exists()})
    return listed


def gallery() -> list[dict]:
    recipes = blocks()
    setup = recipes['Setup']
    result = []
    for title in SHOWN:
        body = recipes[title]
        chart = run(body, setup)
        call = re.findall(r'^(\w+)\(', body, re.M)[-1]  # the call that makes the chart, as run() finds it
        # Each chart fills its card's width, at its own height if it set one.
        result.append({'title': title, 'code': body, 'height': site_height(chart), 'chart': drawn(chart),
                       'kind': 'Chart(options)' if call == 'Chart' else f'{call}()',
                       'lines': len(page_code(body, setup)[1].splitlines()),  # as the editor it opens in numbers them
                       'playground': f'/examples/{slug(title)}'})
    return result


def write() -> int:
    for old in THUMBS.glob('*.*'):
        old.unlink()
    listed = pages()
    shown = {'hero': hero(), 'gallery': gallery()}
    OUT.write_text(json.dumps(shown), encoding='utf-8')
    INDEX.write_text(json.dumps(listed), encoding='utf-8')
    return len(shown['hero']['looks']) + len(listed)


if __name__ == '__main__':
    print(f'{write()} showcase charts')
