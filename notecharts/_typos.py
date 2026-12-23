"""Warnings for likely typos in ECharts options, which ECharts itself ignores without a word."""

import difflib
import functools
import json
import sys
import warnings
from pathlib import Path
from typing import Any

from .js import DATA_KEYS

_PACKAGE = str(Path(__file__).parent)


class OptionWarning(UserWarning):
    """A key in ECharts options that is probably a typo, since ECharts would ignore it.

    Only near misses of a known name warn, such as itemstyle for itemStyle,
    so options newer than notecharts or from an extension stay quiet. Turn
    the warnings off with
    warnings.filterwarnings("ignore", category=nc.OptionWarning).

    Guide: https://dmunish.github.io/notecharts/docs/how-a-chart-is-built
    """


@functools.cache
def _index() -> tuple[int, list]:
    index = json.loads(Path(__file__).with_name('_option_keys.json').read_text(encoding='utf-8'))
    return index['root'], index['nodes']


def check(options: dict, keys: Any = None) -> None:
    """Warn about each key or type in *options* that isn't ECharts' but is close to one that is.
    *keys* limits the check to those top-level keys."""
    root, nodes = _index()
    _walk(nodes, root, options if keys is None else {k: v for k, v in options.items() if k in keys}, '', '')


def _walk(nodes: list, node: int, value: Any, path: str, owner: str) -> None:
    if not node:
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            _walk(nodes, node, item, f'{path}[{i}]', owner)
        return
    if not isinstance(value, dict):
        return
    keys, variants = nodes[node]
    if variants:
        kind = value.get('type')
        if not isinstance(kind, str):
            return
        if kind not in variants:
            if match := _near(kind, variants):
                _warn(f'{path}.type {kind!r} isn\'t a {owner} type; did you mean {match!r}?')
            return
        keys = nodes[variants[kind]][0]
    for key, child in value.items():
        where = f'{path}.{key}' if path else key
        if key in keys:
            if key not in DATA_KEYS:
                _walk(nodes, keys[key], child, where, key)
        elif match := _near(key, keys):
            _warn(f'{where} isn\'t an ECharts option; did you mean {match}?')


def _near(name: str, names: Any) -> str | None:
    if not isinstance(name, str):
        return None
    folded = [n for n in names if n.lower() == name.lower()]
    return (folded or difflib.get_close_matches(name, list(names), n=1, cutoff=0.8) or [None])[0]


def _warn(message: str, category: type[Warning] = OptionWarning) -> None:
    frame, level = sys._getframe(1), 2  # point at the user's code, past notecharts' own frames
    while frame is not None and frame.f_code.co_filename.startswith(_PACKAGE):
        frame, level = frame.f_back, level + 1
    warnings.warn(message, category, stacklevel=level)
