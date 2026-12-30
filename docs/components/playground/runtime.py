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

FILE = '<playground>'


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
            result['chart'] = {'config': config, 'payload': payload}
            result['options'], result['js'] = str(value.to_python()), str(value.to_js())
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
