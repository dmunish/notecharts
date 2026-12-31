"""heatmap: a matrix, or x, y and a value, as coloured cells."""

from typing import Any, Literal

from ..chart import Chart, defaults
from ..js import JS, to_plain
from ..option import Option
from ..palette import PaletteName
from ..palette import palette as sample
from ..themes import look_of
from ._data import Table, _colored_by, _require, _require_numbers, _warn_empty
from ._layout import _NUMBER, _TOOLBOX, _chart, _colors, _crowded, _style
from ._stats import _is_number, _unique

# A diverging scale's ends; its middle is the theme's surface, so values near zero recede on any look.
_DIVERGING = sample('RdBu', 2, reverse=True)
_MAX_LABELLED_CELLS = 200


@_colored_by('Use value= for the numbers that colour the cells')
def heatmap(
    data: Any = None, x: Any = None, y: Any = None, *, value: Any = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw a grid of cells coloured by value.

    ```python
    heatmap(df.corr())
    ```

    Give a matrix as data, such as a correlation or confusion matrix, or
    name three columns with x, y and value. Up to 200 cells show their
    value, rounded to two decimals.

    Guide: https://dmunish.github.io/notecharts/docs/heatmaps

    Args:
        data: A matrix to draw as it is, or a table with a row per cell.
            - A matrix, drawn as it is: a DataFrame such as df.corr(), its
              columns across and its index down, or a 2D array or list of
              rows, numbered from 0. Label an array with
              pd.DataFrame(matrix, index=labels, columns=labels).
            - A DataFrame or dict of columns, which x, y and value name.

        x: The column labels, along the bottom.

        y: The row labels, down the side, the first at the top.

        value: The cell values. Missing cells stay empty.

        title: Text above the chart. A long one wraps.
            The plot moves down to make room for it. Without a title, the
            plot moves up into its space.

        theme: The look. By default "light", or what set_defaults() set.
            - "light": clean and modern, like a product dashboard: vivid
              colours and rounded bars on white.
            - "dark": light's dark twin, for dark notebooks and apps.
            - "editorial": a newspaper graphic: a serif headline, navy and
              brick colours, warm paper.
            - "academic": a journal figure: boxed axes, outlined bars, serif
              type and no animation.
            - "ink", "ink-dark": a poster in greys, with bold condensed type,
              for slides. Up to three series.
            - "studio": bright and playful on deep navy, for social posts.
            - "echarts", "echarts-dark": ECharts' own look, unchanged.
            - A theme dict, from theme() or the ECharts Theme Builder.

        palette: The colour scale, low to high. By default, the look's own.
            Values on both sides of zero then get a diverging scale centred
            on zero, which fades into the background. For low to high, try
            "Viridis", "Teal" or "Blues". For both sides of a midpoint,
            "RdBu" or "PuOr".
            - A palette name, such as "Viridis". Case doesn't matter, and
              "_r" reverses one: "RdBu_r". browse_palettes() shows all 185.
            - A list of colours, low to high.

        width: The width, in pixels or as a CSS size such as "100%".
            By default 700, or what set_defaults() set. Images and videos
            need pixels.

        height: The height, in pixels or as a CSS size.
            By default 500, or what set_defaults() set. Use pixels in a
            notebook: a cell has no height for a percentage to fill.

        options: ECharts options merged over the ones built.
            Use them for anything the keywords don't cover, such as
            {"yAxis": {"name": "USD"}}. Dicts merge key by key; other values
            replace. A "series" dict applies to every series. They override
            the theme.

    Returns:
        The chart, which shows itself as a cell's last expression. Its
        options are plain ECharts, ready to edit; to_python() prints them as
        code to start from.

    Raises:
        TypeError: a needed argument is missing. The message names it.

        ValueError: one of these:
            - a column isn't in data, or the columns differ in length;
            - the values are text, not numbers;
            - value holds a list for a cell (a matrix goes in as data);
            - data on its own isn't a matrix.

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

        >>> visits = pd.DataFrame({"day": ["Mon", "Mon", "Tue", "Tue"],
        ...                        "hour": ["9", "17", "9", "17"],
        ...                        "visits": [120, 340, 95, 310]})
        >>> heatmap(visits, x="hour", y="day", value="visits", palette="Blues")

    See Also:
        - scatter: the points behind a correlation.
    """
    style = _style(locals())
    if data is not None and x is None and y is None and value is None:
        xs, ys, columns = _matrix(data)
        cells = [[xc, yc, v] for xc, column in zip(xs, columns) for yc, v in zip(ys, column)]
        if not cells:
            _warn_empty()
    else:
        _require('heatmap', x=x, y=y, value=value)
        columns = Table(data).columns({'x': x, 'y': y, 'value': value})
        if any(isinstance(v, list) for v in to_plain(columns['value'])):
            raise ValueError('value holds a list for a cell, such as a row of a matrix: it takes one number per cell. '
                             'Pass a matrix as data instead: heatmap(pd.DataFrame(matrix, index=y, columns=x)).')
        xs, ys = _unique(map(str, columns['x'])), _unique(map(str, columns['y']))
        cells = [[str(a), str(b), v] for a, b, v in zip(columns['x'], columns['y'], columns['value'])]
    _require_numbers('heatmap', {Table(data).name(value) or 'value' if value is not None else 'data': [v for _, _, v in cells]},
                     parsed=False)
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
