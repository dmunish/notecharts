"""What the templates share: the style keywords, the Chart they end in, the bands around the plot, the
small-multiples matrix, and the toolbox and number format every chart carries."""

import math
from typing import Any

from .._merge import merge
from ..chart import Chart, defaults
from ..js import JS, to_plain
from ..palette import palette as sample
from ..themes import look_of
from ._data import Table
from ._stats import _is_number, _nice, _unique

STYLE_KEYWORDS = ('title', 'palette', 'options', 'theme', 'width', 'height')
_TOOLBOX = {'feature': {'saveAsImage': {}}}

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
    if 'legend' in base:  # ECharts reads a component's subtype from the option only, never the theme
        base['legend']['type'] = 'scroll'
    given = style.pop('options') or {}
    options, layout = _bands(frozenset())(merge(base, given), given)
    chart = Chart(options, **style)
    chart._layout = layout
    return chart


def _bands(own: frozenset | None) -> Any:
    """A layout step that reclaims the bands the theme keeps for a title and a legend, decided from
    the merged options so that options added later (Chart.with_options) are fitted too. *own* holds
    the grid keys the user has given, which stay theirs; None when the user gave a whole grid list."""
    def fit(options: dict, given: dict) -> tuple[dict, Any]:
        grid = given.get('grid')
        mine = None if own is None or isinstance(grid, list) else own | set(grid or ())
        if mine is None or 'xAxis' not in options or isinstance(options.get('grid', {}), list):
            return options, _bands(mine)
        bands = ({} if 'title' in options else {'top': 40}) | (
            {'bottom': 80} if 'visualMap' in options
            else {} if (options.get('legend') or {}).get('show') else {'bottom': 24})
        grid = {k: v for k, v in (options.get('grid') or {}).items() if k in mine or k not in ('top', 'bottom')}
        grid |= {k: v for k, v in bands.items() if k not in mine}
        return {**{k: v for k, v in options.items() if k != 'grid'}, **({'grid': grid} if grid else {})}, _bands(mine)
    return fit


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


def _shared(axis: dict, columns: list[list]) -> dict:
    """The keys that make an axis the same in every panel, from all the *columns* it draws."""
    values = [v for column in columns for v in column if v is not None]
    kind = axis.get('type', 'value')
    if kind == 'category':
        return {'data': _unique(values)}
    if kind == 'time':
        return {'min': min(values), 'max': max(values), 'splitNumber': 3} if values else {}
    numbers_ = [v for v in values if _is_number(v)]
    if not numbers_:
        return {}
    low, high, step = _nice(min(numbers_), max(numbers_), bool(axis.get('scale')))
    return {'min': low, 'max': high, 'interval': step}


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
    shared = {side: _shared(first[side], columns_) for side, columns_ in drawn.items()}
    series = [[{**s, 'name': s.get('name', fallback)} for s in panel['series']] for panel in panels]
    names = _unique(s['name'] for panel in series for s in panel)
    look = look_of(defaults().replace(theme=style['theme']).theme)
    legend = legend and len(names) > 1
    above = look.legend is not None
    title = style['title'] is not None
    # A look that puts its legend above the plot keeps room for it in the top band: use it only when a legend shows.
    top = look.top if (legend and above) or (title and not above) else look.legend if title else 40
    zoom = 'yAxisIndex' if horizontal else 'xAxisIndex'
    headers = {'x': {'show': True, 'data': [str(c) for c in col_order], 'levelSize': 24},
               'y': {'show': True, 'data': [str(r) for r in row_order], 'levelSize': 64}}
    titles = {'data': [{'coord': list(place), 'value': str(r if col_ref is None else c)}
                       for place, (r, c) in zip(places, cells)],
              'label': {'position': 'insideTopLeft'}}
    base = {
        **({'dataset': [panel['dataset'] for panel in panels]} if 'dataset' in first else {}),
        'matrix': {
            'top': top,
            'bottom': look.bottom if legend and not above else 8,
            'left': look.left, 'right': look.right,
            **(headers if grid else {'x': {'show': False, 'length': shape[0]}, 'y': {'show': False, 'length': shape[1]}}),
            **({} if grid else {'body': titles}),
        },
        'grid': [{'coordinateSystem': 'matrix', 'coord': list(place), 'top': 12 if grid else 28, 'bottom': 24}
                 for place in places],
        **{side: [{k: v for k, v in panel[side].items() if k not in ('name', 'nameLocation', 'nameGap')}
                  | shared.get(side, {}) | {'gridIndex': i} for i, panel in enumerate(panels)]
           for side in ('xAxis', 'yAxis')},
        'tooltip': first['tooltip'],
        'legend': {'show': legend},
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
