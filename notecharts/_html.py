"""The HTML a chart becomes: a fragment, which is a <div> and the <script> that draws into it, and a
whole page around one."""

import html
from collections.abc import Set
from functools import lru_cache
from pathlib import Path
from typing import Any

from .js import to_json

_HERE = Path(__file__).parent


def _compact(name: str, parts: Set[str]) -> list[str]:
    """A script file's lines, stripped, without comments and blank lines, and with the file a
    ``// include`` line names in its place. The lines from ``// only a b`` to its ``// end`` stay only
    when *parts* holds a or b."""
    lines, kept = [], [True]
    for line in map(str.strip, (_HERE / name).read_text(encoding='utf-8').splitlines()):
        if line.startswith('// only '):
            kept.append(kept[-1] and not parts.isdisjoint(line.split()[2:]))
        elif line == '// end':
            kept.pop()
        elif kept[-1] and line.startswith('// include '):
            lines += _compact(line.removeprefix('// include '), parts)
        elif kept[-1] and line and not line.startswith('//'):
            lines.append(line)
    return lines


@lru_cache(maxsize=None)
def script(parts: frozenset[str]) -> str:
    """chart.js with only the *parts* a chart needs, on one line: every chart's output carries a copy, and a
    notebook stores each output line as a JSON line of its own."""
    return ' '.join(_compact('chart.js', parts))


# What a chart may need beyond the script's core (chart.py's _parts), and what only an export needs.
DRAWING = frozenset({'title', 'names', 'numbers', 'pie', 'labels', 'tables', 'times', 'mixed', 'maps'})
EXPORT = frozenset({'export', 'video'})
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


def fragment(config: dict[str, Any], payload: str, parts: frozenset[str], width: str, height: str) -> str:
    """The <div> of a chart of *width* x *height* and the script, with the *parts* it needs, that draws it
    from *config* and *payload*."""
    style = html.escape(f'width:{width};height:{height}')
    return (
        f'<div id="{config["id"]}" style="{style}"></div>'
        f'<script>({script(parts)})({to_json(config)},{payload});</script>'
    )


def page(fragment: str) -> str:
    """A whole HTML document around *fragment*."""
    return _PAGE.format(fragment)
