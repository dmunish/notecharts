"""The playground's Python side: run a script as a notebook cell and describe what its last line shows."""

import ast
import json
import sys
import traceback
import types
from io import StringIO

# The package imports IPython.display for notebook display only; a stub saves downloading IPython.
display = types.ModuleType('IPython.display')
display.HTML = lambda html: html
display.display = lambda *values: [print(v) for v in values]
sys.modules.setdefault('IPython', types.ModuleType('IPython'))
sys.modules.setdefault('IPython.display', display)

import notecharts  # noqa: E402
from notecharts._code import Code  # noqa: E402

FILE = '<playground>'


def run(code: str) -> str:
    out, result = StringIO(), {}
    stdout, sys.stdout = sys.stdout, out
    try:
        tree = ast.parse(code, FILE)
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        namespace = {'__name__': '__main__'}
        exec(compile(tree, FILE, 'exec'), namespace)
        value = eval(compile(ast.Expression(last.value), FILE, 'eval'), namespace) if last else None
        if isinstance(value, notecharts.Chart):
            config, payload = value.with_options(width='100%', height='100%')._bundle()
            result['chart'] = {'config': config, 'payload': payload, 'theme': value.theme
                               if isinstance(value.theme, str) else 'custom'}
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
