"""Run every example file and keep what the site shows of it.

An example is one file, docs/examples/<id>.py, that runs on its own from a
fresh interpreter and ends in a chart. A header of comment lines comes first:

    # title: Draw the daily highs
    # data: seattle-weather
    # guide: /docs/quickstart

Then the code. A line "# ---" marks where a step's new lines start: a page
shows the lines after it, with the rest a click away, and the playground gets
all of it. Pages include an example by id, <Example id="..." />.

Writes generated/examples/<id>.json (what a page shows) and
public/nc/looks/<id>.json (the chart in every look, fetched when asked for).
"""

import ast
import json
import re
import urllib.request
from pathlib import Path

import pandas as pd

import notecharts
from notecharts.themes import THEMES
from snippets import DARK, DOCS, drawn, quiet_exports

EXAMPLES = DOCS / 'examples'
OUT = DOCS / 'generated' / 'examples'
LOOKS_OUT = DOCS / 'public' / 'nc' / 'looks'
CACHE = DOCS / '.cache' / 'data'
HEADER = re.compile(r'^# (\w+): (.*)$')
MARKER = '# ---'
ROWS = 5


def parse(path: Path) -> dict:
    """The header's fields, the full code and the lines a page shows."""
    lines = path.read_text(encoding='utf-8').rstrip().split('\n')
    meta = {}
    while lines and (field := HEADER.match(lines[0])):
        meta[field[1]] = field[2].strip()
        lines.pop(0)
    while lines and not lines[0].strip():
        lines.pop(0)
    if 'title' not in meta:
        raise SystemExit(f'{path.name}: the header needs a "# title: " line')
    marked = [i for i, line in enumerate(lines) if line.strip() == MARKER]
    if len(marked) > 1:
        raise SystemExit(f'{path.name}: one "{MARKER}" line at most')
    if marked:
        above, below = lines[:marked[0]], lines[marked[0] + 1:]
        code, shown = '\n'.join(above + below), '\n'.join(below).strip('\n')
    else:
        code = shown = '\n'.join(lines)
    return {'id': path.stem, **meta, 'code': code + '\n', 'shown': shown, 'partial': bool(marked)}


def cached(read):
    """*read* (pd.read_csv, pd.read_json) with URLs fetched once per machine, so a build doesn't refetch the cast."""
    def wrapper(source, *args, **kwargs):
        if isinstance(source, str) and source.startswith('https://'):
            local = CACHE / re.sub(r'[^\w.-]', '_', source.split('://', 1)[1])
            if not local.exists():
                CACHE.mkdir(parents=True, exist_ok=True)
                with urllib.request.urlopen(source) as response:
                    local.write_bytes(response.read())
            source = local
        return read(source, *args, **kwargs)
    return wrapper


def table(frame) -> dict:
    """The first rows of the data an example drew, as text, and its size."""
    if not isinstance(frame, pd.DataFrame):
        frame = frame.to_pandas()  # polars
    head = frame.head(ROWS)
    rows = [['' if pd.isna(v) else str(v) for v in row] for row in head.itertuples(index=False)]
    return {'columns': [str(c) for c in head.columns], 'rows': rows, 'size': list(frame.shape)}


def run(example: dict):
    """What the example's last line shows, and the DataFrame it drew from."""
    tree = ast.parse(example['code'], example['id'])
    last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    namespace: dict = {'__name__': '__main__'}
    exec(compile(tree, example['id'], 'exec'), namespace)
    value = eval(compile(ast.Expression(last.value), example['id'], 'eval'), namespace) if last else None
    if value is None:
        raise SystemExit(f'{example["id"]}.py: the last line must show something: a chart, a table or a value')
    # The data is the frame the header names, else the last one the code assigned.
    names = [t.id for node in tree.body if isinstance(node, ast.Assign) for t in node.targets
             if isinstance(t, ast.Name)]
    frames = [n for n in names if hasattr(namespace.get(n), 'columns') and hasattr(namespace.get(n), 'shape')]
    data = example.get('table') or (frames[-1] if frames else None)
    return value, (namespace[data] if data else None)


def build(path: Path) -> dict:
    example = parse(path)
    try:
        value, data = run(example)
    except SystemExit:
        raise
    except Exception as error:
        raise SystemExit(f'{path.relative_to(DOCS)}: {type(error).__name__}: {error}') from error
    shown = {**example, 'playground': f'/examples/{path.stem}'}
    if data is not None:
        shown['table'] = table(data)
    if not isinstance(value, notecharts.Chart):
        # A step that shows data, or what a call printed, rather than a chart.
        return shown | ({'output_table': table(value)} if hasattr(value, 'columns') else {'output': str(value)})
    shown |= {'chart': drawn(value), 'options': str(value.to_python()),
              'theme': value.theme if isinstance(value.theme, str) else None,
              'js': str(value.to_js()), 'renderer': value.renderer, 'looks': list(THEMES)}
    if isinstance(value.theme, str) and value.theme in DARK:
        shown['dark'] = drawn(value.with_options(theme=DARK[value.theme]))
    looks = {look: drawn(value.with_options(theme=look)) for look in THEMES}
    (LOOKS_OUT / f'{path.stem}.json').write_text(json.dumps(looks), encoding='utf-8')
    return shown


def write() -> int:
    for folder in (OUT, LOOKS_OUT):
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob('*.json'):
            old.unlink()
    paths = sorted(EXAMPLES.glob('*.py'))
    read_csv, read_json = pd.read_csv, pd.read_json
    pd.read_csv, pd.read_json = cached(read_csv), cached(read_json)
    try:
        with quiet_exports():
            for path in paths:
                (OUT / f'{path.stem}.json').write_text(json.dumps(build(path), allow_nan=False), encoding='utf-8')
    finally:
        pd.read_csv, pd.read_json = read_csv, read_json
    return len(paths)


if __name__ == '__main__':
    print(f'{write()} examples built')
