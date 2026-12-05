import json
import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which('node')


@pytest.fixture
def run_js():
    """Run a chart's browser-side script in Node; returns what reached ECharts."""
    if NODE is None:
        pytest.skip('node is not installed')

    def run(chart, export: str | None = None, eval: bool = True) -> dict:
        proc = subprocess.run(
            [NODE, str(Path(__file__).with_name('render_in_node.js')), *([] if eval else ['no-eval'])],
            input=chart._html(export),
            capture_output=True, text=True, encoding='utf-8', check=True,
        )
        return json.loads(proc.stdout)

    return run
