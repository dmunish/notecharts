"""Draw the landing page's charts from the skill's recipes, which tests/test_skill.py keeps running.

Writes generated/showcase.json: {slug: {title, code, height, chart, playground}}.
"""

import json
import re
from pathlib import Path

from snippets import DOCS, drawn, share, site_height

RECIPES = DOCS.parent / 'skills' / 'notecharts' / 'references' / 'recipes.md'
SHOWN = ['Traffic in layers', 'Neon donut', 'Seats in parliament', 'Hours of daylight', 'Fuel economy ridges']
OUT = DOCS / 'generated' / 'showcase.json'


def blocks() -> dict[str, str]:
    """Each recipe's first Python block, by its heading; the setup block under 'Setup'."""
    text = RECIPES.read_text(encoding='utf-8')
    found = {}
    for part in re.split(r'^## ', text, flags=re.M)[1:]:
        title = part.split('\n', 1)[0].strip()
        if code := re.search(r'```python\n(.*?)```', part, re.S):
            found[title] = code[1]
    return found


def write() -> int:
    recipes = blocks()
    setup = recipes['Setup']
    result = {}
    for title in SHOWN:
        namespace: dict = {'__name__': '__main__'}
        exec(setup, namespace)
        body = recipes[title]
        lines = body.rstrip().split('\n')
        # The recipe's last statement is the chart: everything from its first line on is the expression.
        start = max(i for i, line in enumerate(lines) if line.startswith('Chart(') or re.match(r'^\w+\(', line))
        exec('\n'.join(lines[:start]), namespace)
        chart = eval('\n'.join(lines[start:]), namespace)
        slug = re.sub(r'\W+', '-', title.lower()).strip('-')
        # Each chart fills its card's width, at its own height if it set one.
        result[slug] = {'title': title, 'code': body, 'height': site_height(chart), 'chart': drawn(chart),
                        'playground': share(setup + '\n' + body)}
    OUT.write_text(json.dumps(result), encoding='utf-8')
    return len(result)


if __name__ == '__main__':
    print(f'{write()} showcase charts')
