"""The playground's look and renderer pickers rewrite the reader's code (docs/components/playground/runtime.py).
The module runs in Pyodide, so restyle() is taken out of its source."""

import ast
import subprocess
import sys
from pathlib import Path

import pytest

SOURCE = Path(__file__).parents[1] / 'docs' / 'components' / 'playground' / 'runtime.py'
wanted = [n for n in ast.parse(SOURCE.read_text(encoding='utf-8')).body
          if getattr(n, 'name', None) == 'restyle' or isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == 'TAKES']
namespace = {'ast': ast}
exec(compile(ast.Module(wanted, []), str(SOURCE), 'exec'), namespace)
restyle = namespace['restyle']


@pytest.mark.parametrize('before, keyword, after', [
    ('line(df, "a")', 'theme', 'line(df, "a", theme="ink")'),
    ('line(df, "a", theme="dark")', 'theme', 'line(df, "a", theme="ink")'),
    ('Chart({"a": "é"},\n      height=240,\n)', 'theme', 'Chart({"a": "é"},\n      height=240, theme="ink"\n)'),
    ('Chart()', 'renderer', 'Chart(renderer="ink")'),
    ('chart', 'theme', 'chart.with_options(theme="ink")'),
    ('line(df, "é")', 'renderer', 'line(df, "é").with_options(renderer="ink")'),
    ('x = 1\nline(x)  # the chart', 'theme', 'x = 1\nline(x, theme="ink")  # the chart'),
    ('x = 1', 'theme', 'x = 1'),
    ('chart.show()', 'theme', 'chart.with_options(theme="ink").show()'),
    ('line(x).show()', 'theme', 'line(x, theme="ink").show()'),
    ('line(x, theme="dark").with_options(renderer="svg")', 'theme', 'line(x, theme="ink").with_options(renderer="svg")'),
])
def test_a_picker_sets_the_keyword_on_the_shown_chart(before, keyword, after):
    result = restyle(before, keyword, 'ink')
    ast.parse(result)
    assert result == after


def test_show_puts_the_last_chart_in_the_playground():
    script = """
import json, sys, types
http = types.ModuleType('pyodide.http')
http.open_url = None
sys.modules |= {'pyodide': types.ModuleType('pyodide'), 'pyodide.http': http}
exec(compile(open(sys.argv[1], encoding='utf-8').read(), 'runtime.py', 'exec'))
code = 'from notecharts import bar, line\\nfor make in (bar, line):\\n    make([3, 1, 2]).show()'
assert "'type': 'line'" in json.loads(run(code))['options'].replace('"', "'")
assert 'chart' not in json.loads(run('x = 1'))
swatches = json.loads(run('from notecharts import browse_palettes\\nbrowse_palettes(["Teal"])'))
assert 'nc-swatches' in swatches['html'] and not swatches['stdout']
"""
    subprocess.run([sys.executable, '-c', script, str(SOURCE)], check=True, cwd=SOURCE.parents[3])
