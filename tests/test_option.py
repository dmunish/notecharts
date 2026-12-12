import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip('pyright')
pytestmark = pytest.mark.slow


def test_valid_options_type_check_and_wrong_values_do_not():
    examples = Path(__file__).with_name('typed_options.py')
    command = [sys.executable, '-m', 'pyright', '--outputjson', '--pythonpath', sys.executable, str(examples)]
    result = subprocess.run(command, capture_output=True, text=True, cwd=examples.parents[1])
    errors = [d for d in json.loads(result.stdout)['generalDiagnostics'] if d['severity'] == 'error']
    lines = examples.read_text(encoding='utf-8').splitlines()
    assert [lines[e['range']['start']['line']].split(':')[0] for e in errors] == ['wrong'], errors
