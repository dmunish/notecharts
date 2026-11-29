from __future__ import annotations

from typing import Any, TypedDict

from ..chart import Chart
from ..palette import ColorFormat, Palette, PaletteName
from . import _style


class PaletteOptions(TypedDict, total=False):
    """A palette plus ``Palette`` keyword arguments, e.g. ``{"palette": "Viridis", "value": "+0.2"}``."""
    palette: PaletteName | str | list[str]
    format: ColorFormat
    value: float | str
    saturation: float | str
    alpha: float
    reverse: bool


PaletteSpec = PaletteName | str | list[str] | PaletteOptions | None


class Template(Chart):
    """A Chart built from data with a shared look.

    Subclasses build the base options; this adds the title, font and colours, then deep-merges
    the user's ``options`` on top. In ``options``, a ``"series"`` dict applies to every series.
    """

    def __init__(
        self,
        base: dict,
        *,
        title: str | None,
        font: str | None,
        colors: list[str] | None,
        options: dict | None,
        **chart: Any,
    ):
        if title is not None:
            base['title'] = _style.title(title)
        if font is not None:
            base['textStyle'] = {'fontFamily': font}
        if colors is not None:
            base['color'] = colors
        super().__init__(merge(base, options or {}), **chart)


def colors(palette: PaletteSpec, n: int) -> list[str] | None:
    """*n* colours from a ``palette`` argument, or None to keep ECharts' defaults."""
    if palette is None:
        return None
    if isinstance(palette, dict):
        spec = dict(palette)
        return Palette(spec.pop('palette'), n, **spec)
    return Palette(palette, n)


def shade(color: str, **adjustments: Any) -> str:
    """*color* with ``value``/``saturation``/``alpha`` adjustments, as in ``Palette``."""
    return Palette(color, 1, **adjustments)[0]


def columns(frame: Any, y: str | dict) -> dict:
    """*y* (a column name, or ``{"series name": column}``) resolved against a DataFrame."""
    return {name: frame[col] for name, col in y.items()} if isinstance(y, dict) else {y: frame[y]}


def named_series(y: Any) -> list[tuple[str, Any]]:
    """``{"name": values}`` or a single list of values as (name, values) pairs."""
    return [(str(k), v) for k, v in y.items()] if isinstance(y, dict) else [('value', y)]


def merge(base: dict, overrides: dict) -> dict:
    """Deep-merge *overrides* into a copy of *base*; a dict under ``series`` updates each series."""
    merged = dict(base)
    for key, value in overrides.items():
        current = merged.get(key)
        if key == 'series' and isinstance(value, dict) and isinstance(current, list):
            merged[key] = [merge(series, value) for series in current]
        elif isinstance(value, dict) and isinstance(current, dict):
            merged[key] = merge(current, value)
        else:
            merged[key] = value
    return merged
