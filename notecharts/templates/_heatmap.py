"""heatmap: a matrix, or x, y and a value, as coloured cells."""

from typing import Any, Literal

from ..chart import Chart, defaults
from ..js import JS, to_plain
from ..option import Option
from ..palette import PaletteName
from ..palette import palette as sample
from ..themes import look_of
from ._data import Table, _require
from ._layout import _NUMBER, _TOOLBOX, _chart, _colors, _crowded, _style
from ._stats import _is_number, _unique

# A diverging scale's ends; its middle is the theme's surface, so values near zero recede on any look.
_DIVERGING = sample('RdBu', 2, reverse=True)
_MAX_LABELLED_CELLS = 200


def heatmap(
    data: Any = None, x: Any = None, y: Any = None, *, value: Any = None,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw a grid of cells coloured by value: a matrix, or a value at each pair of categories.

    Use it for correlation and confusion matrices, or a measure by two categories, such as
    sales by weekday and hour. Up to 200 cells show their value, rounded to two decimals, and
    the column labels turn sideways when they don't fit. A scale below the grid maps colours
    to values.

    Args:
        data: A DataFrame or a dict of columns, read by x, y and value; or, with those left
            out, a matrix to draw as it is: a DataFrame such as df.corr(), its columns across
            and its index down (numbered rows for a polars frame), or a 2D array or a list of
            rows, numbered from 0. To label one, such as a confusion matrix, pass
            pd.DataFrame(matrix, index=labels, columns=labels).
        x: The column labels, along the bottom.
        y: The row labels, down the side, the first at the top.
        value: The cell values. Missing cells stay empty.
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The colour scale, low to high: a palette name, or a list of colours. By
            default, the theme's scale; values on both sides of zero get a diverging scale
            centred on zero, where it fades into the background. Names are
            case-insensitive, and "_r" runs one backwards, "RdBu_r"; editors complete all
            185, and browse_palettes() shows them. Good ones:
            sequential, for low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            diverging, for both sides of a midpoint: "RdBu", "PuOr", "BrBG".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. By default
            "light", or the one set_defaults() set. One of:
            "light": Google Sans and quiet axes; for notebooks and apps.
            "dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "ink", "ink-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "echarts", "echarts-dark": ECharts' own looks.
            Or an ECharts theme dict: a look adjusted by theme(), or JSON from the ECharts
            Theme Builder (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%", which
            fills the output cell or the page. By default 700, or what set_defaults() set.
            Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. By default 500, or
            what set_defaults() set. A percentage needs a parent with a height, which a
            notebook cell doesn't have, so give a number.

    Returns:
        The chart, which shows itself as a cell's last expression. Its options attribute holds
        the ECharts options built, to read and edit in place; to_python() writes them as code to
        go on from, for changes options= can't make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data, the columns differ in length, value holds a list
            for a cell (a matrix goes in as data), or data on its own isn't a matrix.

    Examples:
        A correlation matrix:

        >>> penguins = pd.DataFrame({"bill": [39.1, 47.5, 49.5, 40.3, 49.1],
        ...                          "flipper": [181, 217, 195, 186, 221],
        ...                          "mass": [3750, 5200, 3650, 3800, 5100]})
        >>> heatmap(penguins.corr(), title="Correlation")

        A confusion matrix from an array, labelled:

        >>> matrix, labels = np.array([[50, 3], [8, 39]]), ["cat", "dog"]
        >>> heatmap(pd.DataFrame(matrix, index=labels, columns=labels),
        ...         title="Actual class (rows) by predicted class (columns)")

        A value at each pair of categories:

        >>> visits = pd.DataFrame({"day": ["Mon", "Mon", "Tue", "Tue"], "hour": ["9", "17", "9", "17"],
        ...                        "visits": [120, 340, 95, 310]})
        >>> heatmap(visits, x="hour", y="day", value="visits", palette="Blues")

    See Also:
        scatter: the points behind a correlation.
    """
    style = _style(locals())
    if data is not None and x is None and y is None and value is None:
        xs, ys, columns = _matrix(data)
        cells = [[xc, yc, v] for xc, column in zip(xs, columns) for yc, v in zip(ys, column)]
    else:
        _require('heatmap', x=x, y=y, value=value)
        columns = Table(data).columns({'x': x, 'y': y, 'value': value})
        if any(isinstance(v, list) for v in to_plain(columns['value'])):
            raise ValueError('value holds a list for a cell, such as a row of a matrix: it takes one number per cell. '
                             'Pass a matrix as data instead: heatmap(pd.DataFrame(matrix, index=y, columns=x)).')
        xs, ys = _unique(map(str, columns['x'])), _unique(map(str, columns['y']))
        cells = [[str(a), str(b), v] for a, b, v in zip(columns['x'], columns['y'], columns['value'])]
    present = [v for v in to_plain([v for _, _, v in cells]) if _is_number(v)] or [0]
    low, high = min(present), max(present)
    diverging = low < 0 < high
    if diverging:
        low, high = -max(-low, high), max(-low, high)
    # A sequential scale comes from the theme's gradientColor; a diverging one depends on the data.
    if (spec := style.pop('palette')) is not None:
        scale = {'inRange': {'color': _colors(spec, 7)}}
    elif diverging:
        surface = look_of(defaults().replace(theme=theme).theme).surface
        scale = {'inRange': {'color': sample([_DIVERGING[0], surface, _DIVERGING[1]], 7)}}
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


def _matrix(data: Any) -> tuple[list[str], list[str], list]:
    """A matrix's column labels, row labels and columns: a DataFrame's own, or an array's or a list of
    rows', numbered from 0."""
    if hasattr(data, 'columns'):
        return ([str(c) for c in data.columns], [str(i) for i in getattr(data, 'index', range(len(data)))],
                [data[c] for c in data.columns])
    rows = to_plain(data)
    if not (isinstance(rows, list) and rows and all(isinstance(row, list) for row in rows) and len({*map(len, rows)}) == 1
            and not any(isinstance(v, (list, dict)) for row in rows for v in row)):
        raise ValueError('heatmap() needs x, y and value, or a matrix: a DataFrame, a 2D array, or a list of rows '
                         'of equal length.')
    return [str(i) for i in range(len(rows[0]))], [str(i) for i in range(len(rows))], list(zip(*rows))
