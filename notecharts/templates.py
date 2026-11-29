"""Ready-made charts: ordinary ECharts options (``dataset`` + ``encode``) built from your data and
styled by the ``"notecharts"`` theme, 700px wide by default. ``chart.options`` shows what was
built, to copy and adapt.

Data works the same everywhere. With *data* (a DataFrame or a dict of columns), every reference is
a column name; without it, references are the values themselves. Where several series are allowed,
a list makes one series per column and a dict names them: ``y={"Sales": "sales_usd"}``.
"""

from __future__ import annotations

from typing import Any, TypedDict

from typing_extensions import Unpack

from ._merge import merge
from .chart import Chart, Renderer
from .option import Option
from .palette import PaletteName
from .palette import palette as sample
from .themes import ThemeName

_TOOLBOX = {'feature': {'restore': {}, 'saveAsImage': {'pixelRatio': 3}}}
_WIDTH = 700  # a full-width chart is awkward in a notebook; the examples use 650-700px


class Style(TypedDict, total=False):
    """Keywords every template accepts."""
    title: str
    palette: PaletteName | str | list[str] | dict
    """A palette name, ready colours, or ``palette()`` keywords: ``{"palette": "Viridis", "reverse": True}``."""
    font: str
    """Font family for all text, loaded from Google Fonts."""
    options: Option
    """ECharts options deep-merged on top; a ``"series"`` dict applies to every series."""
    width: str | int
    height: str | int
    theme: ThemeName | dict
    renderer: Renderer
    pixel_ratio: float


def bar(data: Any = None, x: Any = None, y: Any = None, **style: Unpack[Style]) -> Chart:
    """Bars of one or more *y* series over the categories in *x*."""
    return _categorical('bar', data, x, y, {'axisPointer': {'type': 'shadow'}}, style)


def line(data: Any = None, x: Any = None, y: Any = None, **style: Unpack[Style]) -> Chart:
    """Lines of one or more *y* series over the categories in *x*."""
    return _categorical('line', data, x, y, {}, style)


def scatter(data: Any = None, x: Any = None, y: Any = None, z: Any = None, **style: Unpack[Style]) -> Chart:
    """Points at (*x*, *y*), or in 3D with *z*."""
    columns = _columns(data, {'x': x, 'y': y, 'z': z})
    points = [list(point) for point in zip(*columns.values())]
    if z is None:
        base = {'xAxis': {'scale': True}, 'yAxis': {'scale': True},
                'series': [{'type': 'scatter', 'data': points}]}
    else:
        base = {'grid3D': {}, 'xAxis3D': {}, 'yAxis3D': {}, 'zAxis3D': {},
                'series': [{'type': 'scatter3D', 'data': points}]}
    return _chart({**base, 'tooltip': {}, 'toolbox': _TOOLBOX}, 1, style)


def pie(data: Any = None, names: Any = None, values: Any = None, **style: Unpack[Style]) -> Chart:
    """Slices sized by *values*, labelled by *names*; or ``values={"name": value, ...}``."""
    if isinstance(values, dict):
        names, values = list(values), list(values.values())
    columns = _columns(data, {'name': names, 'value': values})
    encode = {'value': 'value'} | ({'itemName': 'name'} if names is not None else {})
    return _chart({
        'dataset': {'source': _rows(columns)},
        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
        'legend': {},
        'toolbox': _TOOLBOX,
        'series': [{'type': 'pie', 'encode': encode}],
    }, len(columns['value']), style)


def radar(data: Any = None, axes: list | None = None, names: Any = None, values: dict | None = None,
          max: float | list | dict | None = None, **style: Unpack[Style]) -> Chart:
    """One polygon per row of *data* over the *axes* columns (default: all but *names*), or per
    entry of ``values={"series name": [value per axis]}``. *max* sets axis maximums: one number,
    a list, or ``{"axis": max}``; ECharts picks them by default."""
    if values is None:
        rows = _rows(_columns(data, {name: name for name in axes or data if name != names}))
        axes = list(rows[0]) if rows else []
        labels = _columns(data, {'name': names})['name'] if names else [f'Series {i + 1}' for i in range(len(rows))]
        values = {str(label): list(row.values()) for label, row in zip(labels, rows)}
    if isinstance(max, dict):
        limits = [max.get(axis) for axis in axes]
    elif isinstance(max, list):
        limits = max + [None] * (len(axes) - len(max))
    else:
        limits = [max] * len(axes)
    indicator = [{'name': axis} | ({'max': limit} if limit is not None else {}) for axis, limit in zip(axes, limits)]
    return _chart({
        'radar': {'indicator': indicator},
        'tooltip': {'trigger': 'item'},
        'legend': {},
        'toolbox': _TOOLBOX,
        'series': [{'type': 'radar', 'name': name, 'data': [{'name': name, 'value': v}]} for name, v in values.items()],
    }, len(values), style)


def _categorical(kind: str, data: Any, x: Any, y: Any, pointer: dict, style: Style) -> Chart:
    x_name = x if data is not None and isinstance(x, str) else 'x'
    series = _series(data, y)
    columns = _columns(data, {x_name: x, **series})
    return _chart({
        'dataset': {'source': _rows(columns)},
        'xAxis': {'type': 'category'},
        'yAxis': {},
        'tooltip': {'trigger': 'axis', **pointer},
        'legend': {},
        'dataZoom': {'type': 'inside'},
        'toolbox': merge(_TOOLBOX, {'feature': {'magicType': {'type': ['line', 'bar', 'stack']}}}),
        'series': [{'type': kind, 'name': name, 'encode': {'x': x_name, 'y': name}} for name in series],
    }, len(series), style)


def _chart(base: dict, n_colors: int, style: Style) -> Chart:
    style = dict(style)
    if (title := style.pop('title', None)) is not None:
        base['title'] = {'text': title}
    if (font := style.pop('font', None)) is not None:
        base['textStyle'] = {'fontFamily': font}
    if (spec := style.pop('palette', None)) is not None:
        base['color'] = spec if isinstance(spec, list) else (
            sample(n=n_colors, **spec) if isinstance(spec, dict) else sample(spec, n_colors))
    return Chart(merge(base, style.pop('options', None) or {}), **{'theme': 'notecharts', 'width': _WIDTH, **style})


def _series(data: Any, y: Any) -> dict[str, Any]:
    """Series name to column reference."""
    if isinstance(y, dict):
        return {str(name): ref for name, ref in y.items()}
    if data is not None:
        return {name: name for name in ([y] if isinstance(y, str) else y)}
    return {'value': y}


def _columns(data: Any, refs: dict[str, Any]) -> dict[str, list]:
    """Each reference resolved to a list: a column of *data*, or the given values."""
    columns = {name: list(data[ref] if data is not None and isinstance(ref, str) else ref)
               for name, ref in refs.items() if ref is not None}
    if len({len(c) for c in columns.values()}) > 1:
        raise ValueError(f'Columns differ in length: { {name: len(c) for name, c in columns.items()} }')
    return columns


def _rows(columns: dict[str, list]) -> list[dict]:
    return [dict(zip(columns, row)) for row in zip(*columns.values())]
