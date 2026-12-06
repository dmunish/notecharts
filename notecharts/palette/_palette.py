from __future__ import annotations

import importlib

from ._catalog import PALETTES, PaletteName
from ._color import RGBA, adjust, parse, to_css

NAMES = {name.lower(): name for name in PALETTES}

_PADDING = 0.1  # sequential/diverging palettes skip their extremes, which are often near-white/black
_GRADIENT_STOPS = 5


def palette(
    palette: PaletteName | str | list[str],
    n: int,
    *,
    reverse: bool = False,
    lighten: float = 0.0,
    saturate: float = 0.0,
    alpha: float = 1.0,
) -> list[str]:
    """*n* CSS colours, e.g. for ECharts' ``color`` option.

    Args:
        palette: A palette name (case-insensitive; see ``browse_palettes()``), one colour, or a
            list of colours to blend between, opacity included (``"#4e79a700"`` is transparent). Qualitative palettes (Set2, Tableau, ...) give their
            own colours in order, repeating if needed; the others are sampled evenly.
        n: Number of colours.
        reverse: Reverse the palette before taking colours.
        lighten: Brightness shift in [-1, 1]; negative darkens.
        saturate: Saturation shift in [-1, 1]; negative desaturates.
        alpha: Opacity in [0, 1], multiplying the colours' own.
    """
    return _colors(palette, n, reverse, lighten, saturate, alpha)


def gradient(
    palette: PaletteName | str | list[str],
    *,
    horizontal: bool = False,
    reverse: bool = False,
    lighten: float = 0.0,
    saturate: float = 0.0,
    alpha: float = 1.0,
) -> dict:
    """An ECharts linear gradient through *palette* (as for ``palette``), top to bottom or left
    to right, for any single-colour option such as ``itemStyle.color`` or ``areaStyle.color``."""
    stops = _colors(palette, _GRADIENT_STOPS, reverse, lighten, saturate, alpha)
    return {
        'type': 'linear', 'x': 0, 'y': 0, 'x2': int(horizontal), 'y2': int(not horizontal),
        'colorStops': [{'offset': i / (len(stops) - 1), 'color': c} for i, c in enumerate(stops)],
    }


def _colors(spec, n, reverse, lighten, saturate, alpha) -> list[str]:
    if not isinstance(n, int) or n <= 0:
        raise ValueError(f'n must be a positive integer, got {n!r}.')
    for name, amount, low in (('lighten', lighten, -1), ('saturate', saturate, -1), ('alpha', alpha, 0)):
        if not low <= amount <= 1:
            raise ValueError(f'{name} must be in [{low}, 1], got {amount!r}.')
    source, qualitative = _source(spec)
    if reverse:
        source = source[::-1]
    if qualitative:
        picked = [source[i % len(source)] for i in range(n)]
    else:
        picked = _sample(source, n, _PADDING if isinstance(spec, str) else 0.0)
    return [to_css(adjust(color, lighten, saturate), alpha) for color in picked]


def _source(spec: str | list[str]) -> tuple[list[RGBA], bool]:
    """The palette's colours, and whether it is qualitative."""
    if isinstance(spec, str):
        if name := NAMES.get(spec.lower()):
            module, attribute = f'palettable.{PALETTES[name]}'.rsplit('.', 1)
            source = getattr(importlib.import_module(module), attribute)
            return [(*(c / 255 for c in rgb), 1.0) for rgb in source.colors], source.type == 'qualitative'
        try:
            return [parse(spec)], False
        except ValueError:
            raise ValueError(f'Unknown palette or color {spec!r}; see browse_palettes().') from None
    if isinstance(spec, list) and spec:
        return [parse(color) for color in spec], False
    raise TypeError(f'palette must be a name, a color or a non-empty list of colors, got {spec!r}.')


def _sample(source: list[RGBA], n: int, padding: float) -> list[RGBA]:
    """*n* evenly spaced colours along the piecewise-linear gradient through *source*."""
    last = len(source) - 1
    if n == 1 or last == 0:
        return [source[len(source) // 2]] * n
    sampled = []
    for i in range(n):
        position = last * (padding + (1 - 2 * padding) * i / (n - 1))
        left = min(int(position), last - 1)
        t = position - left
        sampled.append(tuple(a + (b - a) * t for a, b in zip(source[left], source[left + 1])))
    return sampled
