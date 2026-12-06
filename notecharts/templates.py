"""Ready-made charts: ordinary ECharts options built from your data and styled by the
``"notecharts"`` theme, 700px wide by default. ``chart.options`` shows what was built, to copy
and adapt.

Data works the same everywhere. With *data* (a DataFrame or a dict of columns), every reference is
a column name; without it, references are the values themselves. Where several series are allowed,
a list makes one series per column and a dict names them: ``y={"Sales": "sales_usd"}``.
``group="column"`` instead makes one series per value of that column.
"""

from __future__ import annotations

import bisect
import datetime
import numbers
from typing import Any, TypedDict

from typing_extensions import Unpack

from ._merge import merge
from .chart import Chart, Renderer
from .js import JS, to_plain
from .option import Option
from .palette import PaletteName
from .palette import palette as sample
from .themes import THEMES, ThemeName

_TOOLBOX = {'feature': {'restore': {}, 'saveAsImage': {'pixelRatio': 3}}}
_WIDTH = 700  # a full-width chart is awkward in a notebook; the examples use 650-700px
_THEME: ThemeName = 'notecharts'
# A diverging scale's ends; its middle is the theme's surface, so values near zero recede on any look.
_DIVERGING = sample('RdBu', 2, reverse=True)
_MAX_LABELLED_CELLS = 200

# Rounds to 2 decimals; adding 0 turns the -0 that rounding leaves on tiny negatives into 0.
_NUMBER = JS("function (v) { return v == null ? '' : (Math.round(v * 100) / 100 + 0).toLocaleString(); }")


class Style(TypedDict, total=False):
    """Keywords every template accepts."""
    title: str
    palette: PaletteName | str | list[str] | dict
    """A palette name, ready colours, or ``palette()`` keywords: ``{"palette": "Viridis", "reverse": True}``."""
    font: str
    """Font family for all text, loaded from Google Fonts."""
    options: Option | dict[str, Any]
    """ECharts options deep-merged on top; a ``"series"`` dict applies to every series."""
    width: str | int
    height: str | int
    theme: ThemeName | dict
    renderer: Renderer
    pixel_ratio: float


def bar(data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, stack: bool = False,
        horizontal: bool = False, **style: Unpack[Style]) -> Chart:
    """Bars of one or more *y* series over the categories in *x*. *stack* piles the series up;
    *horizontal* lays the bars sideways, first category on top."""
    return _cartesian('bar', data, x, y, group, style, stack=stack, horizontal=horizontal)


def line(data: Any = None, x: Any = None, y: Any = None, *, group: Any = None,
         **style: Unpack[Style]) -> Chart:
    """Lines of one or more *y* series over *x*: a numeric axis for numbers (e.g. epochs), a time
    axis for dates, categories otherwise."""
    return _cartesian('line', data, x, y, group, style)


def scatter(data: Any = None, x: Any = None, y: Any = None, z: Any = None, *, group: Any = None,
            **style: Unpack[Style]) -> Chart:
    """Points at (*x*, *y*), or in 3D with *z*; one colour per *group* value."""
    columns = _columns(data, {'x': x, 'y': y, 'z': z, 'group': group})
    groups = columns.pop('group', None)
    points: dict[str | None, list] = {}
    for i, point in enumerate(zip(*columns.values())):
        points.setdefault(str(groups[i]) if groups else None, []).append(list(point))
    kind = 'scatter' if z is None else 'scatter3D'
    series = [{'type': kind, 'data': p} | ({'name': name} if name is not None else {}) for name, p in points.items()]
    if z is None:
        base = {'xAxis': {'scale': True}, 'yAxis': {'scale': True}}
    else:
        base = {'grid3D': {}, 'xAxis3D': {}, 'yAxis3D': {}, 'zAxis3D': {}}
    return _chart({**base, 'tooltip': {}, 'legend': {'show': len(series) > 1}, 'toolbox': _TOOLBOX,
                   'series': series}, len(series), style)


def histogram(data: Any = None, x: Any = None, *, bins: int | list = 20, **style: Unpack[Style]) -> Chart:
    """The distribution of *x* in *bins* equal-width bins, or between the given bin edges.
    Missing values are left out."""
    values = sorted(v for v in _columns(data, {'x': x})['x'] if _is_number(v))
    edges = list(bins) if not isinstance(bins, int) else _even_edges(values, bins)
    counts = [0] * (len(edges) - 1)
    for v in values:
        if edges[0] <= v <= edges[-1]:
            counts[min(bisect.bisect_right(edges, v) - 1, len(counts) - 1)] += 1
    name = x if isinstance(x, str) else None
    return _chart({
        # The axis ends on the outer bin edges, which ECharts labels in full: round them like the ticks.
        'xAxis': {'type': 'value', 'min': edges[0], 'max': edges[-1], 'splitLine': {'show': False},
                  'axisLabel': {'formatter': _NUMBER, 'hideOverlap': True}}
                 | ({'name': name, 'nameLocation': 'middle', 'nameGap': 36} if name else {}),
        'yAxis': {'type': 'value'},
        'tooltip': {'trigger': 'item', 'formatter': JS(
            "function (p) { var f = function (v) { return v.toLocaleString(undefined, {maximumFractionDigits: 3}); };"
            " return f(p.value[0]) + ' – ' + f(p.value[1]) + '<br><b>' + p.value[2].toLocaleString() + '</b>'; }")},
        'toolbox': _TOOLBOX,
        'series': [{
            'type': 'custom', 'name': name or 'count',
            'data': [[lo, hi, n] for lo, hi, n in zip(edges, edges[1:], counts)],
            'encode': {'x': [0, 1], 'y': 2},
            # Bars span their bin exactly, with a 1px gap; ECharts has no histogram series.
            'renderItem': JS(
                "function (params, api) {"
                " var a = api.coord([api.value(0), api.value(2)]), b = api.coord([api.value(1), 0]);"
                " return {type: 'rect', shape: {x: a[0] + 0.5, y: a[1], width: Math.max(b[0] - a[0] - 1, 0),"
                " height: b[1] - a[1]}, style: api.style()}; }"),
        }],
    }, 1, style)


def boxplot(data: Any = None, x: Any = None, y: Any = None, **style: Unpack[Style]) -> Chart:
    """Box-and-whisker plots of *y*: one box per *x* group, per column in a list of *y*
    columns, or a single box. Whiskers reach the furthest points within 1.5 IQR of the box;
    points beyond are drawn as outliers."""
    if x is not None:
        columns = _columns(data, {'group': x, 'y': y})
        groups: dict[str, list] = {}
        for g, v in zip(columns['group'], columns['y']):
            groups.setdefault(str(g), []).append(v)
    else:
        groups = _columns(data, _series(data, y))
    boxes, outliers = [], []
    for name, values in groups.items():
        values = sorted(v for v in values if _is_number(v))
        q1, median, q3 = (_quantile(values, q) for q in (0.25, 0.5, 0.75))
        low, high = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        inside = [v for v in values if low <= v <= high]
        boxes.append([inside[0], q1, median, q3, inside[-1]])
        outliers += [[name, v] for v in values if not low <= v <= high]
    return _chart({
        'xAxis': {'type': 'category', 'data': list(groups)},
        'yAxis': {'type': 'value', 'scale': True},
        'tooltip': {'trigger': 'item'},
        'toolbox': _TOOLBOX,
        'series': [
            {'type': 'boxplot', 'name': 'box', 'data': boxes},
            {'type': 'scatter', 'name': 'outliers', 'data': outliers, 'symbolSize': 6,
             'itemStyle': {'color': '#9ca3af'}},
        ],
    }, 1, style)


def heatmap(data: Any = None, x: Any = None, y: Any = None, value: Any = None,
            **style: Unpack[Style]) -> Chart:
    """Coloured cells: *value* at each (*x*, *y*) pair, or a whole matrix such as ``df.corr()``
    (columns across, index down) when only *data* is given. Values on both sides of zero get a
    diverging colour scale centred on zero."""
    if x is None and y is None and value is None:
        xs, ys = [str(c) for c in data.columns], [str(i) for i in getattr(data, 'index', range(len(data)))]
        cells = [[xc, yc, v] for xc, column in zip(xs, data.columns) for yc, v in zip(ys, data[column])]
    else:
        columns = _columns(data, {'x': x, 'y': y, 'value': value})
        xs, ys = _unique(map(str, columns['x'])), _unique(map(str, columns['y']))
        cells = [[str(a), str(b), v] for a, b, v in zip(columns['x'], columns['y'], columns['value'])]
    style = dict(style)
    present = [v for _, _, v in cells if _is_number(v)] or [0]
    low, high = min(present), max(present)
    diverging = low < 0 < high
    if diverging:
        low, high = -max(-low, high), max(-low, high)
    # A sequential scale comes from the theme's gradientColor; a diverging one depends on the data.
    if (spec := style.pop('palette', None)) is not None:
        scale = {'inRange': {'color': _colors(spec, 7)}}
    elif diverging:
        scale = {'inRange': {'color': sample([_DIVERGING[0], _surface(style.get('theme', _THEME)), _DIVERGING[1]], 7)}}
    else:
        scale = {}
    return _chart({
        'xAxis': {'type': 'category', 'data': xs, 'axisLabel': {'interval': 0, 'rotate': 45 if _crowded(xs) else 0}},
        'yAxis': {'type': 'category', 'data': ys, 'inverse': True, 'axisLabel': {'interval': 0}},
        'visualMap': {'min': low, 'max': high, **scale},
        'tooltip': {'trigger': 'item', 'formatter': JS(
            "function (p) { return p.value[1] + ' · ' + p.value[0] + '<br><b>'"
            " + (p.value[2] == null ? '–' : p.value[2].toLocaleString(undefined, {maximumFractionDigits: 3})) + '</b>'; }")},
        'toolbox': _TOOLBOX,
        'series': [{'type': 'heatmap', 'data': cells,
                    'label': {'show': len(cells) <= _MAX_LABELLED_CELLS,
                              'formatter': JS(f'function (p) {{ return ({_NUMBER.js})(p.value[2]); }}')}}],
    }, None, style)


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
        rows = _rows(_columns(data, {name: name for name in axes or getattr(data, 'columns', data) if name != names}))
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


def _cartesian(kind: str, data: Any, x: Any, y: Any, group: Any, style: Style,
               stack: bool = False, horizontal: bool = False) -> Chart:
    def flip(a, b):  # horizontal charts put categories on the y axis
        return (b, a) if horizontal else (a, b)

    if group is None:
        x_name = x if data is not None and isinstance(x, str) else 'x'
        refs = _series(data, y)
        xs = _resolve(data, x)
        xs = xs if hasattr(xs, 'dtype') else list(xs)  # read twice: as given for the axis type, and plain
        columns = _columns(data, {x_name: xs, **refs}, plain=True)
        source = {'dataset': {'source': _rows(columns)}}
        series = [{'name': name, 'encode': dict(zip('xy', flip(x_name, name)))} for name in refs]
    else:
        columns = _columns(data, {'x': x, 'y': y, 'group': group})
        xs, source, pairs = columns['x'], {}, {}
        for a, b, g in zip(columns['x'], columns['y'], columns['group']):
            pairs.setdefault(str(g), []).append(list(flip(a, b)))
        series = [{'name': name, 'data': points} for name, points in pairs.items()]
    axis = {'type': _axis_type(xs) if kind == 'line' else 'category'}
    if axis['type'] != 'category':  # dense numeric or time lines read better without dots and vertical grid
        axis['splitLine'] = {'show': False}
        series = [s | {'showSymbol': False} for s in series]
    if axis['type'] == 'value':  # x values such as years or epochs: no zero baseline, no thousands separator
        axis |= {'scale': True, 'axisLabel': {'formatter': JS('function (v) { return String(v); }')},
                 'axisPointer': {'label': {'formatter': JS('function (p) { return String(p.value); }')}}}
    return _chart({
        **source,
        **({'xAxis': {}, 'yAxis': axis | {'inverse': True}} if horizontal else {'xAxis': axis, 'yAxis': {}}),
        'tooltip': {'trigger': 'axis'} | ({'axisPointer': {'type': 'shadow'}} if kind == 'bar' else {}),
        'legend': {'show': len(series) > 1},
        'dataZoom': {'type': 'inside', **({'yAxisIndex': 0} if horizontal else {})},
        # A line switched to bars keeps the line's style, including the theme's ring round each dot,
        # which outlines thin bars in the surface colour until they vanish.
        'toolbox': merge(_TOOLBOX, {'feature': {'magicType': {'type': ['line', 'bar', 'stack'],
                                                              'option': {'bar': {'itemStyle': {'borderWidth': 0}}}}}}),
        'series': [{'type': kind, **s} | ({'stack': 'total'} if stack else {}) for s in series],
    }, len(series), style)


def _chart(base: dict, n_colors: int | None, style: Style) -> Chart:
    """Apply the shared keywords and make the Chart; *n_colors* is how many series colours the
    palette provides (None when a template uses the palette itself)."""
    style = dict(style)
    if (title := style.pop('title', None)) is not None:
        base['title'] = {'text': title}
    if (font := style.pop('font', None)) is not None:
        base['textStyle'] = {'fontFamily': font}
    if (spec := style.pop('palette', None)) is not None and n_colors:
        base['color'] = _colors(spec, n_colors)
    if 'legend' in base:  # ECharts reads a component's subtype from the option only, never the theme
        base['legend']['type'] = 'scroll'
    # Reclaim the bands the theme keeps for a title and a legend.
    grid = ({} if 'title' in base else {'top': 40}) | (
        {'bottom': 80} if 'visualMap' in base else {} if base.get('legend', {}).get('show') else {'bottom': 24})
    if 'xAxis' in base and grid:
        base['grid'] = grid
    return Chart(merge(base, style.pop('options', None) or {}), **{'theme': _THEME, 'width': _WIDTH, **style})


def _colors(spec: Any, n: int) -> list[str]:
    """Colours from a ``palette`` keyword: ready colours as given, else *n* sampled."""
    if isinstance(spec, list):
        return spec
    return sample(n=n, **spec) if isinstance(spec, dict) else sample(spec, n)


def _surface(theme: ThemeName | dict) -> str:
    """The background colour of a theme given by name or as an object; white when it doesn't say."""
    theme = THEMES.get(theme, theme) if isinstance(theme, str) else theme
    return theme.get('backgroundColor', '#ffffff') if isinstance(theme, dict) else '#ffffff'


def _axis_type(values: Any) -> str:
    dtype = getattr(values, 'dtype', None)
    if getattr(dtype, 'kind', None) == 'M' or str(dtype).startswith('Date'):  # spares boxing every timestamp
        return 'time'
    values = list(values)
    if values and all(_is_number(v) for v in values):
        return 'value'
    if values and all(isinstance(v, datetime.date) for v in values):
        return 'time'
    return 'category'


def _is_number(v: Any) -> bool:
    return isinstance(v, numbers.Real) and not isinstance(v, bool) and v == v


def _even_edges(values: list, n: int) -> list[float]:
    low, high = (values[0], values[-1]) if values else (0, 1)
    if low == high:
        low, high = low - 0.5, high + 0.5
    return [low + (high - low) * i / n for i in range(n + 1)]


def _quantile(sorted_values: list, q: float) -> float:
    """Linear interpolation between closest ranks, as numpy's default."""
    position = (len(sorted_values) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (position - lower)


def _unique(values) -> list:
    return list(dict.fromkeys(values))


def _crowded(labels: list[str]) -> bool:
    """Whether the longest label is wider than its share of a 600 px plot, at about 6.5 px a character."""
    return bool(labels) and max(map(len, labels)) * 6.5 + 4 > 600 / len(labels)


def _series(data: Any, y: Any) -> dict[str, Any]:
    """Series name to column reference."""
    if isinstance(y, dict):
        return {str(name): ref for name, ref in y.items()}
    if data is not None:
        return {name: name for name in ([y] if isinstance(y, str) else y)}
    return {'value': y}


def _columns(data: Any, refs: dict[str, Any], plain: bool = False) -> dict[str, list]:
    """Each reference resolved to a list: a column of *data*, or the given values. *plain* gives
    the values as ``Chart`` sends them, which is much faster for large DataFrame columns."""
    convert = (lambda v: to_plain(v if hasattr(v, 'dtype') else list(v))) if plain else list
    columns = {name: convert(_resolve(data, ref)) for name, ref in refs.items() if ref is not None}
    if len({len(c) for c in columns.values()}) > 1:
        raise ValueError(f'Columns differ in length: { {name: len(c) for name, c in columns.items()} }')
    return columns


def _resolve(data: Any, ref: Any) -> Any:
    return data[ref] if data is not None and isinstance(ref, str) else ref


def _rows(columns: dict[str, list]) -> list[dict]:
    return [dict(zip(columns, row)) for row in zip(*columns.values())]
