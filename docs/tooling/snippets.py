"""Run every ```python run block in the content and keep what it shows.

Blocks run in page order in one namespace per page, as cells of a notebook do.
A block whose last expression is a Chart gives the chart's payload (and its
dark twin's, for looks that have one); HTML it displays is kept as it is; any
other value gives its text. A block
that raises fails the build, except in generated reference pages, whose
examples tests/test_docstrings.py already runs with a real browser.

Writes generated/snippets/<page>.json: {sha1 of code: result}. The engine's
code-block plugin reads it by the same key.
"""

import ast
import base64
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import traceback
import warnings
import zlib
from pathlib import Path

import notecharts
from notecharts import chart as chart_module
from notecharts._code import Code
from notecharts._html import DRAWING, EXPORT, script

DOCS = Path(__file__).parents[1]
CONTENT = DOCS / 'content' / 'docs'
OUT = DOCS / 'generated' / 'snippets'
FENCE = re.compile(r'^```python run[^\n]*\n(.*?)^```$', re.S | re.M)
PRELUDE = 'import numpy as np\nimport pandas as pd\nimport notecharts as nc\nfrom notecharts import *\n'
DARK = {'light': 'dark', 'ink': 'ink-dark', 'echarts': 'echarts-dark'}
SITE_HEIGHT = '420px'
DISPLAYED: list[str] = []  # the HTML a block displayed itself, as browse_palettes() does


def key(code: str) -> str:
    return hashlib.sha1(code.strip().encode()).hexdigest()[:16]


def share(code: str) -> str:
    """The playground link that opens *code*: raw deflate, base64url, in the hash."""
    packed = zlib.compressobj(9, zlib.DEFLATED, -15)
    data = packed.compress(code.encode()) + packed.flush()
    return '/playground#code=' + base64.urlsafe_b64encode(data).decode().rstrip('=')


def site_height(chart) -> str:
    """The height *chart* is drawn at on the site: its own if it set one, else the site's.

    A size equal to the default counts as not set: settings read back as CSS, whoever gave them.
    """
    return SITE_HEIGHT if chart.height == chart_module.defaults().height else chart.height


def drawn(chart) -> dict:
    """What a page needs to draw *chart*: its config and payload, filling its box, and the box's height."""
    config, payload, _ = chart.with_options(width='100%', height='100%')._bundle()
    return {'config': config, 'payload': payload, 'height': site_height(chart)}


def name(chart) -> str:
    """What a screen reader calls *chart*: its own title, else what it draws, such as "Bar chart"."""
    title, series = chart.options.get('title') or {}, chart.options.get('series') or {}
    title, series = (part[0] if isinstance(part, list) else part for part in (title, series))
    return title.get('text') or f'{series.get("type", "")} chart'.strip().capitalize()


def show(value) -> dict:
    if isinstance(value, notecharts.Chart):
        result = {'chart': drawn(value), 'title': name(value)}
        if isinstance(value.theme, str) and value.theme in DARK:
            result['dark'] = drawn(value.with_options(theme=DARK[value.theme]))
        return result
    if value is None or isinstance(value, (chart_module.Image, chart_module.Video)):
        return {}
    return {'output': str(value) if isinstance(value, Code) else repr(value)}


def alone(code: str) -> bool:
    """Whether a block runs without the blocks before it, so its playground link can carry it alone."""
    try:
        with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
            warnings.simplefilter('ignore')
            exec(compile(code, '<block>', 'exec'), {'__name__': '__main__'})
    except Exception:
        return False
    return True


def run_page(path: Path) -> dict:
    """Every block of the page, run in order in one namespace."""
    text = path.read_text(encoding='utf-8')
    blocks = [m[1] for m in FENCE.finditer(text)]
    if not blocks:
        return {}
    strict = 'reference: true' not in text.split('---', 2)[1]
    namespace: dict = {'__name__': '__main__'}
    exec(PRELUDE, namespace)
    results, earlier = {}, []
    for code in blocks:
        tree = ast.parse(code)
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        stdout = io.StringIO()
        # Docstring examples lean on the prelude's names; guides import what they use.
        lead = '' if strict else PRELUDE + '\n'
        result: dict = {'playground': share(lead + (code if alone(lead + code) else ''.join(c + '\n' for c in earlier) + code))}
        DISPLAYED.clear()  # alone() ran the block too
        try:
            with contextlib.redirect_stdout(stdout):
                exec(compile(tree, str(path), 'exec'), namespace)
                value = eval(compile(ast.Expression(last.value), str(path), 'eval'), namespace) if last else None
            result |= show(value)
        except Exception:
            error = traceback.format_exc(limit=-1)
            if strict:
                raise SystemExit(f'{path.relative_to(DOCS)}: a block failed\n\n{code}\n\n{error}')
            result['error'] = error.strip().splitlines()[-1]
            print(f'  warning: {path.name}: {result["error"]}', file=sys.stderr)
        if DISPLAYED:
            result['html'] = ''.join(DISPLAYED)
        if printed := stdout.getvalue():
            result['output'] = printed + result.get('output', '')
        results[key(code)] = result
        earlier.append(code)
    return results


@contextlib.contextmanager
def quiet_exports():
    """Run examples in a scratch folder, with exports that write placeholders and displayed HTML kept.

    The site shows charts; test_export.py checks real files.
    """
    image, encode = chart_module.render_image, chart_module.encode
    browser = sys.modules['notecharts.palette._browser']  # the function palette hides the package
    display, browser.display = browser.display, lambda html: DISPLAYED.append(html.data)
    chart_module.render_image = lambda page: b''
    chart_module.encode = lambda format, fps, frames: b''
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as scratch:
        os.chdir(scratch)
        try:
            yield
        finally:
            os.chdir(cwd)
            chart_module.render_image, chart_module.encode, browser.display = image, encode, display


def write() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob('*.json'):
        old.unlink()
    (DOCS / 'public' / 'nc').mkdir(parents=True, exist_ok=True)
    # One rendering path: the site draws with the very script the notebook output carries.
    (DOCS / 'public' / 'nc' / 'chart.js').write_text(script(DRAWING | EXPORT) + '\n', encoding='utf-8')
    count = 0
    with quiet_exports():
        for path in sorted(CONTENT.rglob('*.mdx')):
            results = run_page(path)
            name = path.relative_to(CONTENT).with_suffix('').as_posix().replace('/', '__')
            (OUT / f'{name}.json').write_text(json.dumps(results), encoding='utf-8')
            count += len(results)
    return count


if __name__ == '__main__':
    print(f'{write()} blocks run')
