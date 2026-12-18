"""Draw the landing page's charts.

The hero is the quickstart's chart, drawn in every look; the gallery comes from the skill's recipes, which
tests/test_skill.py keeps running.

Writes generated/showcase.json: {hero: {code, looks: {look: {chart, dark?}}, options}, gallery: [{title, code,
kind, lines, height, chart, playground}]}.
"""

import json
import re
from pathlib import Path

from snippets import DARK, DOCS, drawn, share, site_height

RECIPES = DOCS.parent / 'skills' / 'notecharts' / 'references' / 'recipes.md'
SHOWN = ['Traffic in layers', 'Neon donut', 'Seats in parliament', 'Hours of daylight', 'Fuel economy ridges',
         'Where the money goes']
LOOKS = ['editorial', 'light', 'academic', 'ink', 'studio', 'echarts']
OUT = DOCS / 'generated' / 'showcase.json'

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
    lines = code.rstrip().split('\n')
    # The last statement is the chart: everything from its first line on is the expression.
    start = max(i for i, line in enumerate(lines) if re.match(r'^\w+\(', line))
    exec('\n'.join(lines[:start]), namespace)
    return eval('\n'.join(lines[start:]), namespace)


def hero() -> dict:
    chart = run(HERO)
    looks = {}
    for look in LOOKS:
        shown = chart.with_options(theme=look)
        looks[look] = {'chart': drawn(shown)} | ({'dark': drawn(shown.with_options(theme=DARK[look]))}
                                                 if look in DARK else {})
    return {'code': HERO, 'looks': looks, 'options': str(chart.to_python()), 'playground': share(HERO)}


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
                       'lines': sum(1 for line in body.splitlines() if line.strip()),
                       'playground': share(setup + '\n' + body)})
    return result


def write() -> int:
    shown = {'hero': hero(), 'gallery': gallery()}
    OUT.write_text(json.dumps(shown), encoding='utf-8')
    return len(shown['hero']['looks']) + len(shown['gallery'])


if __name__ == '__main__':
    print(f'{write()} showcase charts')
