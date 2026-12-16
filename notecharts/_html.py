"""The HTML a chart becomes: a fragment, which is a <div> and the <script> that draws into it, and a
whole page around one."""

import html
from pathlib import Path
from typing import Any

from .js import to_json

# One line: every chart's output carries a copy, and a notebook stores each output line as a JSON line of its own.
SCRIPT = ' '.join(
    line for line in map(str.strip, Path(__file__).with_name('chart.js').read_text(encoding='utf-8').splitlines())
    if line and not line.startswith('//'))
_PAGE = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
</head>
<body>
{}
</body>
</html>
'''


def fragment(config: dict[str, Any], payload: str, width: str, height: str) -> str:
    """The <div> of a chart of *width* x *height* and the script that draws it from *config* and *payload*."""
    style = html.escape(f'width:{width};height:{height}')
    return (
        f'<div id="{config["id"]}" style="{style}"></div>'
        f'<script>({SCRIPT})({to_json(config)},{payload});</script>'
    )


def page(fragment: str) -> str:
    """A whole HTML document around *fragment*."""
    return _PAGE.format(fragment)
