"""The playground's Python side: run a script as a notebook cell and describe what its last line shows."""

import ast
import json
import sys
import traceback
import types
import urllib.request
from io import BytesIO, StringIO

from pyodide.http import open_url

# The package imports IPython for notebook display only; a stub saves downloading it. The shell has a kernel,
# as a notebook's does, so chart.show() displays the chart here instead of opening a browser.
shown = []
display = types.ModuleType('IPython.display')
display.HTML = type('HTML', (), {'__init__': lambda self, data: setattr(self, 'data', data)})
display.display = lambda *values: [shown.append(v) if isinstance(v, (notecharts.Chart, display.HTML)) else print(v) for v in values]
ipython = types.ModuleType('IPython')
ipython.get_ipython = lambda: types.SimpleNamespace(kernel=None)
sys.modules.setdefault('IPython', ipython)
sys.modules.setdefault('IPython.display', display)


def _urlopen(url, *args, _urlopen=urllib.request.urlopen, **kwargs):
    """Fetch an http(s) URL with the browser's own request: Pyodide has no sockets, so pd.read_csv(url) failed."""
    address = url.full_url if isinstance(url, urllib.request.Request) else str(url)
    if not address.startswith(('http://', 'https://')):
        return _urlopen(url, *args, **kwargs)
    response = BytesIO(open_url(address).getvalue().encode())
    response.headers, response.url = {}, address  # what pandas reads from a response besides its bytes
    return response


urllib.request.urlopen = _urlopen

import notecharts  # noqa: E402
from notecharts._code import Code  # noqa: E402
from notecharts.themes import THEMES  # noqa: E402

FILE = '<playground>'


# The calls that take each keyword; any other last line gets it through with_options().
TAKES = {'theme': {'Chart', 'with_options', 'bar', 'line', 'scatter', 'histogram', 'boxplot', 'heatmap', 'pie', 'radar'},
         'renderer': {'Chart', 'with_options'}}


def restyle(code: str, keyword: str, value: str) -> str:
    """*code* with *keyword* (theme or renderer) set to *value* on the chart its last line shows."""
    tree = ast.parse(code)
    if not tree.body or not isinstance(tree.body[-1], ast.Expr):
        return code
    node, data = tree.body[-1].value, code.encode()
    if isinstance(node, ast.Call) and getattr(node.func, 'attr', None) == 'show':
        node = node.func.value  # the chart that chart.show() shows
    starts = [0]
    for line in data.split(b'\n'):
        starts.append(starts[-1] + len(line) + 1)
    start = lambda n: starts[n.lineno - 1] + n.col_offset  # noqa: E731  ast counts columns in bytes
    end = lambda n: starts[n.end_lineno - 1] + n.end_col_offset  # noqa: E731
    text, call = f'"{value}"', isinstance(node, ast.Call)
    # Look along the chain: the keyword may sit on the call that with_options() was added to.
    chain = node
    given = None
    while isinstance(chain, ast.Call) and not given:
        given = next((k for k in chain.keywords if k.arg == keyword), None)
        attribute = isinstance(chain.func, ast.Attribute) and chain.func.attr == 'with_options'
        chain = chain.func.value if attribute else None
    if given:
        a, b, new = start(given.value), end(given.value), text
    elif call and getattr(node.func, 'id', getattr(node.func, 'attr', None)) in TAKES[keyword]:
        a = b = end(node) - 1  # before the closing parenthesis
        before = data[:a].rstrip()
        comma = '' if before.endswith((b'(', b',')) else ','
        a = b = len(before)
        new = f'{comma}{" " if not before.endswith(b"(") else ""}{keyword}={text}'
    else:
        a = b = end(node)
        new = f'.with_options({keyword}={text})'
    return (data[:a] + new.encode() + data[b:]).decode()


def run(code: str) -> str:
    out, result = StringIO(), {}
    stdout, sys.stdout = sys.stdout, out
    shown.clear()
    try:
        tree = ast.parse(code, FILE)
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        namespace = {'__name__': '__main__'}
        exec(compile(tree, FILE, 'exec'), namespace)
        value = eval(compile(ast.Expression(last.value), FILE, 'eval'), namespace) if last else None
        if value is None and shown:
            value = shown[-1]  # there is room for one
        if isinstance(value, notecharts.Chart):
            config, payload, _ = value.with_options(width='100%', height='100%')._bundle()
            result['chart'] = {'config': config, 'payload': payload, 'theme': value.theme
                               if isinstance(value.theme, str) else 'custom'}
            result['options'], result['js'] = str(value.to_python()), str(value.to_js())
            result['renderer'], result['looks'] = value.renderer, list(THEMES)
        elif isinstance(value, display.HTML):
            result['html'] = value.data
        elif isinstance(value, Code):
            result['value'] = str(value)
        elif value is not None:
            result['value'] = repr(value)
    except BaseException as error:  # noqa: BLE001  a script's error is its output
        frames = [f for f in traceback.extract_tb(error.__traceback__) if f.filename == FILE]
        result['error'] = ''.join(traceback.format_exception_only(error)).strip()
        result['line'] = frames[-1].lineno if frames else getattr(error, 'lineno', None)
    finally:
        sys.stdout = stdout
    result['stdout'] = out.getvalue()
    return json.dumps(result)


# Warm up while the page still says "loading": the first chart imports pandas and loads the option index.
import pandas  # noqa: E402,F401

run('from notecharts import bar\nbar(x=["a"], y=[1])')
