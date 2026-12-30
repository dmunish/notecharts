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


def test_an_archive_is_named_by_what_goes_into_it():
    # A browser keeps an archive by its name, so new contents need a new one and the same contents the same one.
    sys.path.insert(0, str(SOURCE.parents[2] / 'tooling'))
    from playground import named
    assert named('a', b'one', b'two') == named('a', b'one', b'two') != named('a', b'one', b'three')
