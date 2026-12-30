"""The playground's Python side (docs/components/playground/runtime.py), run outside Pyodide."""

import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).parents[1] / 'docs' / 'components' / 'playground' / 'runtime.py'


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
