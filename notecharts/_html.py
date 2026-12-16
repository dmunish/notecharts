"""The HTML a chart becomes: a fragment, which is a <div> and the <script> that draws into it, and a
whole page around one."""

import html
from pathlib import Path
from typing import Any

from .js import to_json

_HERE = Path(__file__).parent


def _compact(name: str) -> list[str]:
    """A script file's lines, stripped, without comments and blank lines, and with the file a
    ``// include`` line names in its place."""
    lines = []
    for line in map(str.strip, (_HERE / name).read_text(encoding='utf-8').splitlines()):
        if line.startswith('// include '):
            lines += _compact(line.removeprefix('// include '))
        elif line and not line.startswith('//'):
            lines.append(line)
    return lines


# One line: every chart's output carries a copy, and a notebook stores each output line as a JSON line of its own.
SCRIPT = ' '.join(_compact('chart.js'))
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
