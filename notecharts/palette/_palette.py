"""``Palette``: sample colours from named palettes or from your own colours."""

from __future__ import annotations

import importlib
from typing import get_args

from ._catalog import PALETTES, PaletteName
from ._color import RGB, ColorFormat, adjust, parse, to_string

NAMES = {name.lower(): name for name in PALETTES}
_NAMED_PADDING = 0.1  # skip the extremes of named palettes, which are often near-white/black


def Palette(
    palette: PaletteName | str | list[str],
    n: int,
    format: ColorFormat = 'hex',
    value: float | str | None = None,
    saturation: float | str | None = None,
    alpha: float = 1.0,
    reverse: bool = False,
) -> list[str]:
    """*n* colours sampled from a palette.

    Args:
        palette: A palette name (case-insensitive, see ``PaletteBrowser()``), a single colour
            (repeated *n* times), or a list of colours to interpolate between.
        n: Number of colours.
        format: ``"hex"``, ``"rgb"``, ``"rgba"`` or ``"hsv"``.
        value: HSV brightness: a number in [0, 1] sets it, a string like ``"+0.2"`` shifts it.
        saturation: HSV saturation, set or shifted like *value*.
        alpha: Opacity in [0, 1]; applies to the hex, rgb and rgba formats.
        reverse: Reverse the colour order.
    """
    if not isinstance(n, int) or n <= 0:
        raise ValueError(f'n must be a positive integer, got {n!r}.')
    if format not in get_args(ColorFormat):
        raise ValueError(f'format must be one of {get_args(ColorFormat)}, got {format!r}.')
    for name, spec in (('value', value), ('saturation', saturation)):
        _check_component(name, spec)
    if not 0 <= alpha <= 1:
        raise ValueError(f'alpha must be in [0, 1], got {alpha!r}.')

    colors, padding = _source(palette)
    sampled = _sample(colors, n, padding)
    if reverse:
        sampled.reverse()
    return [to_string(adjust(rgb, value, saturation), format, alpha) for rgb in sampled]


def _source(palette: str | list[str]) -> tuple[list[RGB], float]:
    if isinstance(palette, str):
        if name := NAMES.get(palette.lower()):
            return _load(name), _NAMED_PADDING
        try:
            return [parse(palette)], 0.0
        except ValueError:
            raise ValueError(f'Unknown palette or color {palette!r}; see PaletteBrowser().') from None
    if isinstance(palette, list) and palette:
        return [parse(color) for color in palette], 0.0
    raise TypeError(f'palette must be a name, a color or a non-empty list of colors, got {palette!r}.')


def _load(name: str) -> list[RGB]:
    module, attribute = f'palettable.{PALETTES[name]}'.rsplit('.', 1)
    return [tuple(c / 255 for c in rgb) for rgb in getattr(importlib.import_module(module), attribute).colors]


def _sample(colors: list[RGB], n: int, padding: float) -> list[RGB]:
    """*n* evenly spaced colours along the piecewise-linear gradient through *colors*."""
    last = len(colors) - 1
    if n == 1 or last == 0:
        return [colors[len(colors) // 2]] * n
    sampled = []
    for i in range(n):
        position = last * (padding + (1 - 2 * padding) * i / (n - 1))
        left = min(int(position), last - 1)
        t = position - left
        sampled.append(tuple(a + (b - a) * t for a, b in zip(colors[left], colors[left + 1])))
    return sampled


def _check_component(name: str, spec: float | str | None) -> None:
    if spec is None:
        return
    if isinstance(spec, str):
        if spec.strip()[:1] not in ('+', '-'):
            raise ValueError(f'{name} offsets must start with + or -, got {spec!r}.')
        float(spec)
    elif not 0 <= spec <= 1:
        raise ValueError(f'{name} must be in [0, 1] or an offset like "+0.2", got {spec!r}.')
