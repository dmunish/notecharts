"""What the templates share: the style keywords, the Chart they end in, the bands around the plot, the
small-multiples matrix, and the toolbox and number format every chart carries."""

import math
from typing import Any

from .._merge import merge
from ..chart import Chart, defaults
from ..js import JS, to_json, to_plain
from ..palette import palette as sample
from ..themes import look_of
from ._data import Table
from ._stats import _echarts_step, _is_number, _nice, _unique

STYLE_KEYWORDS = ('title', 'theme', 'palette', 'width', 'height', 'options')
_TOOLBOX = {'feature': {'saveAsImage': {}}}
_MANY = 5000  # points past which a chart shows their mass: smaller dots, and lines thinned to what a pixel can show

# Rounds to 2 decimals; adding 0 turns the -0 that rounding leaves on tiny negatives into 0.
_NUMBER = JS("function (v) { return v == null ? '' : (Math.round(v * 100) / 100 + 0).toLocaleString(); }")


def _style(arguments: dict[str, Any]) -> dict[str, Any]:
    """The shared keywords from a template's arguments, which are its ``locals()`` on entry."""
    return {name: arguments[name] for name in STYLE_KEYWORDS}


def _chart(base: dict, n_colors: int | None, style: dict[str, Any]) -> Chart:
    """Apply the shared keywords and make the Chart; *n_colors* is how many series colours the
    palette provides (None when a template uses the palette itself)."""
    style = dict(style)
    if (title := style.pop('title')) is not None:
        base['title'] = {'text': title}
    if (spec := style.pop('palette', None)) is not None and n_colors:
        base['color'] = _colors(spec, n_colors)
    options = merge(base, style.pop('options') or {})
    if isinstance(legend := options.get('legend'), dict):
        # ECharts reads a component's subtype from the option only, never the theme
        options['legend'] = {'type': 'scroll'} | legend
    return Chart(options, **style)


def _drawn(table: Table, x: Any, ys: list, horizontal: bool) -> dict[str, list]:
    """What each axis of a cartesian facet shows: the *x* values along one and the *ys* along the other."""
    x_values, y_values = [to_plain(table.resolve(x))], [to_plain(table.resolve(ref)) for ref in ys]
    return {'xAxis': y_values if horizontal else x_values, 'yAxis': x_values if horizontal else y_values}


def _facet_refs(facet: Any) -> tuple[Any, Any, bool]:
    """The columns of a ``facet`` as (rows, columns, wrap): a name wraps its panels, a pair is a grid whose
    side may be None."""
    if not isinstance(facet, (tuple, list)):
        return None, facet, True
    if len(facet) == 1 and facet[0] is not None:
        return None, facet[0], True
    if len(facet) != 2 or facet[0] is None and facet[1] is None:
        raise ValueError('facet= is a column name, or a (rows, columns) pair of them, where one may be None.')
    if facet[0] == facet[1]:
        raise ValueError(f'facet= names {facet[0]!r} for both rows and columns: it needs two different columns.')
    return facet[0], facet[1], False


def _require_table(template: str, table: Table, x: Any, facet: Any, need_x: bool = True) -> None:
    """Raise when facet= can't split *data*: it needs columns to take the panels' rows from."""
    refs = [ref for ref in _facet_refs(facet)[:2] if ref is not None]
    if not (hasattr(table.data, 'columns') or isinstance(table.data, dict)):
        raise TypeError(f'{template}() with facet= needs data, a DataFrame or a dict of columns, to split into panels.')
    if need_x and (x is None or not table.is_column(x)):
        raise TypeError(f'{template}() with facet= needs x, the name of a column in data.')
    if not all(table.is_column(ref) for ref in refs):
        raise ValueError('facet= is the name of a column in data (or a pair of them): each value gets a panel.')


def _shared(axes: list[dict], columns: list[list], narrow: bool = False) -> dict:
    """The keys that make the panels' *axes* the same, from all the *columns* they draw. Across *narrow*
    panels, a number axis takes every other tick while that keeps its bounds, so its labels don't touch."""
    values = [v for column in columns for v in column if v is not None]
    kind = axes[0].get('type', 'value')
    if kind == 'category':
        return {'data': _unique(values)}
    if kind == 'time':
        return {'min': min(values), 'max': max(values), 'splitNumber': 3} if values else {}
    numbers_ = [v for v in values if _is_number(v)]
    if not numbers_:
        return {}
    if any(axis.get('max') == 'dataMax' for axis in axes):  # a panel with one value has no ends to fit
        split = 3 if narrow else 5
        return _fitted(numbers_, split) | {'min': min(numbers_), 'max': max(numbers_), 'splitNumber': split}
    low, high, step = _nice(min(numbers_), max(numbers_), bool(axes[0].get('scale')))
    while narrow and round((high - low) / step) % 2 == 0 and (high - low) / step > 2:
        step *= 2
    return {'min': low, 'max': high, 'interval': step}


def _fitted(values: list, split: int = 5, own: Any = None) -> dict:
    """The keys that end a number axis at the first and last of *values*, rather than at the round numbers past
    them. ECharts puts about *split* ticks between them, on round numbers, and an end off those has no label,
    unless the user's *own* axis options put it there."""
    low, high = min(values), max(values)
    if low == high:  # ECharts makes room around a single value
        return {'axisLabel': {'formatter': JS('function (v) { return String(v); }')}}
    step = _echarts_step(low, high, split)
    own = own if isinstance(own, dict) else {}
    ends = [v for v, key in ((low, 'min'), (high, 'max')) if key not in own and abs(v / step - round(v / step)) > 1e-9]
    label = f"{to_json(ends)}.includes(v) ? '' : String(v)" if ends else 'String(v)'
    return {'min': 'dataMin', 'max': 'dataMax', 'axisLabel': {'formatter': JS(f'function (v) {{ return {label}; }}')}}


def _facet(build: Any, table: Table, facet: Any, style: dict[str, Any], drawn: Any, fallback: str = 'y',
           horizontal: bool = False, legend: bool = True, colors: int | None = None) -> Chart:
    """Small multiples: *build* makes the options of one panel from that panel's rows, and the panels go
    into the cells of one matrix. A name wraps its values, in the order they first appear; a pair of names
    is a grid, headed by its values, with a panel only where rows exist. The panels share their axes
    (scales, categories), so they compare, and one legend. *drawn* holds what each axis shows, as lists of
    values, or is a function of the built panels that returns it; an axis it leaves out keeps the panels' own.
    *fallback* names an unnamed series, and *legend* and *colors* let a template with fixed series names
    (a box and its outliers) keep the legend off and one colour."""
    row_ref, col_ref, wrap = _facet_refs(facet)
    keys = {side: to_plain(table.resolve(ref)) if ref is not None else None for side, ref in (('row', row_ref), ('col', col_ref))}
    size = len(next(k for k in keys.values() if k is not None))
    if not size:
        return _chart(build(table), None, style)
    cells: dict[tuple, list[int]] = {}
    for i in range(size):
        cells.setdefault((keys['row'][i] if keys['row'] else None, keys['col'][i] if keys['col'] else None), []).append(i)
    row_order, col_order = (_unique(r for r, _ in cells), _unique(c for _, c in cells))
    cells = {(r, c): cells[r, c] for r in row_order for c in col_order if (r, c) in cells}
    panels = [build(table.take(positions)) for positions in cells.values()]
    n = len(panels)
    grid = row_ref is not None and col_ref is not None
    columns = (n if n <= 3 else math.ceil(math.sqrt(n))) if wrap else len(col_order)
    shape = (columns, math.ceil(n / columns)) if wrap else (len(col_order), len(row_order))
    places = [(i % columns, i // columns) if wrap else (col_order.index(c), row_order.index(r))
              for i, (r, c) in enumerate(cells)]
    first = panels[0]
    drawn = drawn(panels) if callable(drawn) else drawn
    shared = {side: _shared([panel[side] for panel in panels], columns_, side == 'xAxis' and shape[0] >= 3) for side, columns_ in drawn.items()}
    series = [[{**s, 'name': s.get('name', fallback)} for s in panel['series']] for panel in panels]
    names = _unique(s['name'] for panel in series for s in panel)
    look = look_of(defaults().replace(theme=style['theme']).theme)
    legend = legend and len(names) > 1
    bands = look.bands(style['title'] is not None, False, legend)
    zoom = 'yAxisIndex' if horizontal else 'xAxisIndex'
    headers = {'x': {'show': True, 'data': [str(c) for c in col_order], 'levelSize': 24},
               'y': {'show': True, 'data': [str(r) for r in row_order], 'levelSize': 64}}
    titles = {'data': [{'coord': list(place), 'value': str(r if col_ref is None else c)}
                       for place, (r, c) in zip(places, cells)],
              'label': {'position': 'insideTopLeft'}}
    # The axes are shared, so each is named once, by the panel at the foot of the middle column or the start of
    # the middle row: a name can be wider than a panel, so repeated ones would touch.
    named = {'xAxis': places.index(max(place for place in places if place[0] == (shape[0] - 1) // 2)),
             'yAxis': places.index(min(place for place in places if place[1] == (shape[1] - 1) // 2))}
    base = {
        **({'dataset': [panel['dataset'] for panel in panels]} if 'dataset' in first else {}),
        'matrix': {
            'top': bands['top'],
            'bottom': bands['bottom'] if legend and not look.above else 8,
            'left': look.left, 'right': look.right,
            **(headers if grid else {'x': {'show': False, 'length': shape[0]}, 'y': {'show': False, 'length': shape[1]}}),
            **({} if grid else {'body': titles}),
        },
        # The axis names sit in the margin between panels, so every plot keeps the same size.
        'grid': [{'coordinateSystem': 'matrix', 'coord': list(place), 'top': 12 if grid else 28, 'bottom': 24,
                  'outerBoundsMode': 'same', 'outerBoundsContain': 'axisLabel'} for place in places],
        # A panel's width isn't known until it is drawn, so labels that would touch are dropped there.
        **{side: [{k: v for k, v in panel[side].items() if k != 'name' or i == named[side]} | {'nameGap': 8}
                  | shared.get(side, {}) | {'gridIndex': i}
                  | {'axisLabel': (panel[side] | shared.get(side, {})).get('axisLabel', {}) | {'hideOverlap': True}}
                  for i, panel in enumerate(panels)]
           for side in ('xAxis', 'yAxis')},
        'tooltip': first['tooltip'],
        'legend': first.get('legend', {}) | {'show': legend},
        **({'dataZoom': first['dataZoom'] | {zoom: list(range(n))}} if 'dataZoom' in first else {}),
        'toolbox': first['toolbox'],
        'series': [s | {'xAxisIndex': i, 'yAxisIndex': i} | ({'datasetIndex': i} if 'dataset' in first else {})
                   for i, panel in enumerate(series) for s in panel],
    }
    return _chart(base, colors or len(names), style)


def _colors(spec: Any, n: int) -> list[str]:
    """Colours from a ``palette`` keyword: ready colours as given, else *n* sampled."""
    return spec if isinstance(spec, list) else sample(spec, n)


def _crowded(labels: list[str]) -> bool:
    """Whether the longest label is wider than its share of a 600 px plot, at about 6.5 px a character."""
    return bool(labels) and max(map(len, labels)) * 6.5 + 4 > 600 / len(labels)
