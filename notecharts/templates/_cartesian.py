"""bar and line: a category, time or value axis along x, one series per column or per group."""

import datetime
from typing import Any, Literal

from .._merge import merge
from ..chart import Chart
from ..js import JS
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _groups, _require, _require_numbers
from ._layout import _MANY, _TOOLBOX, _chart, _drawn, _facet, _fitted, _require_table, _style
from ._stats import _is_number


@_groups
def bar(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, stack: bool = False,
    horizontal: bool = False, facet: Any = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw bars that compare a value across categories.

    ```python
    bar(df, x="day", y="sales")
    ```

    Bars show the values as given, one per category. Nothing is summed or
    averaged, so aggregate repeated rows first.

    Guide: https://dmunish.github.io/notecharts/docs/bar-charts

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns. A
            Series, array or list on its own is the values to draw. Without
            data, give the values themselves to the other arguments.

        x: The categories, one bar each, in the order given.
            Each appears once, or once per group. By default, the pandas
            index, or 0, 1, 2, ...

        y: The bar heights, as a column name, a list or a dict.
            - "sales": one series.
            - ["sales", "costs"]: a series per column, side by side.
            - {"Sales": "sales_usd", "Costs": "costs_usd"}: series with names
              of your own. Without data, the dict's values are the heights.

        group: A column that says which series each row belongs to.
            Each of its values becomes a series named after it, such as one
            per region.

        stack: Pile the series up, so each bar shows the category's total.

        horizontal: Draw the bars sideways, first category at the top.
            Use it for long category names.

        facet: Split the chart into small panels, one per value.
            Use it to see whether a pattern holds everywhere. The panels
            share their axes and one legend, and follow the order their
            values first appear in. Needs data and x, and works with group=.
            By default, none.
            - "region": a panel per region, up to three in a row, then
              wrapped into a roughly square block.
            - ("region", "year"): a grid, a row per region and a column per
              year.
            - (None, "year"): one row of panels.
            - ("region", None): one column of panels.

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

        palette: The series colours. By default, the look's own.
            For categories, try "Tableau", "Set2" or "Safe" (colour-blind
            safe). For order from low to high, "Viridis" or "Blues". For
            distance from a midpoint, "RdBu".
            - A palette name, such as "Set2". Case doesn't matter, and "_r"
              reverses one: "Viridis_r". browse_palettes() shows all 185.
            - A list of colours, such as ["#4e79a7", "#f28e2b"] or
              palette("Teal", 3).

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
            - a category repeats within a series (the message shows the
              groupby that fixes it);
            - stack=True is given with facet=.

    Examples:
        >>> week = pd.DataFrame({"day": ["Mon", "Tue", "Wed"],
        ...                      "sales": [120, 200, 150], "costs": [90, 110, 120]})
        >>> bar(week, x="day", y="sales", title="Sales this week")

        Two series side by side, then stacked into totals:

        >>> bar(week, x="day", y=["sales", "costs"])
        >>> bar(week, x="day", y=["sales", "costs"], stack=True)

        The count of each value, from a Series and its index:

        >>> bar(pd.Series(["cat", "dog", "cat"]).value_counts())

        Values without a DataFrame, sideways:

        >>> bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150], horizontal=True)

        A label on every bar and a named axis:

        >>> bar(week, x="day", y="sales", options={
        ...     "series": {"label": {"show": True, "position": "top"}},
        ...     "yAxis": {"name": "USD"},
        ... })

        Repeated categories, summed into one bar each first:

        >>> tips = pd.DataFrame({"day": ["Mon", "Mon", "Tue"], "tip": [5, 3, 2]})
        >>> totals = tips.groupby("day", as_index=False)["tip"].sum()
        >>> bar(totals, x="day", y="tip")

        One panel per team, on the same scale:

        >>> teams = pd.DataFrame({"quarter": ["Q1", "Q2"] * 2,
        ...                       "sales": [4, 6, 2, 3],
        ...                       "team": ["red", "red", "blue", "blue"]})
        >>> bar(teams, x="quarter", y="sales", facet="team")

    See Also:
        - line: the same data as lines. Use it for change over time, where
          the order of the categories matters.
        - histogram: how one variable is spread out, binned for you. Use it
          rather than bar() on raw values.
        - Chart: ECharts options written by hand, for charts no template
          draws.
    """
    return _cartesian('bar', data, x, y, group, _style(locals()), stack=stack, horizontal=horizontal, facet=facet)


@_groups
def line(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, facet: Any = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw lines that show how values change: over time, epochs, or along x.

    ```python
    line(df, x="date", y="close")
    ```

    The x axis follows the data. Dates get a time axis, numbers a value axis
    that starts at the data, and anything else categories in the order
    given. On a time or value axis, lines drop their dots to keep dense
    data clear.

    Past 5,000 points, only the lowest and highest of the points that share
    a pixel are drawn, which looks the same and zooms fast; zoom in to see
    the rest. Lines with gaps, or with x values spread unevenly, draw every
    point. {"series": {"sampling": "none"}} in options draws every point of
    any line.

    Guide: https://dmunish.github.io/notecharts/docs/line-charts

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns. A
            Series, array or list on its own is the values to draw. Without
            data, give the values themselves to the other arguments.

        x: The x values: dates, numbers or categories.
            By default, the pandas index, or 0, 1, 2, ... Call
            to_timestamp() on pandas periods for a time axis.

        y: The y values, as a column name, a list or a dict.
            A missing value (None, NaN) breaks the line, and a point with no
            neighbour keeps its dot.
            - "loss": one line.
            - ["loss", "val_loss"]: a line per column.
            - {"Train": "loss", "Validation": "val_loss"}: lines with names
              of your own. Without data, the dict's values are the y values.

        group: A column that says which series each row belongs to.
            Each of its values becomes a series named after it, such as one
            per region.

        facet: Split the chart into small panels, one per value.
            Use it to see whether a pattern holds everywhere. The panels
            share their axes and one legend, and follow the order their
            values first appear in. Needs data and x, and works with group=.
            By default, none.
            - "region": a panel per region, up to three in a row, then
              wrapped into a roughly square block.
            - ("region", "year"): a grid, a row per region and a column per
              year.
            - (None, "year"): one row of panels.
            - ("region", None): one column of panels.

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

        palette: The series colours. By default, the look's own.
            For categories, try "Tableau", "Set2" or "Safe" (colour-blind
            safe). For order from low to high, "Viridis" or "Blues". For
            distance from a midpoint, "RdBu".
            - A palette name, such as "Set2". Case doesn't matter, and "_r"
              reverses one: "Viridis_r". browse_palettes() shows all 185.
            - A list of colours, such as ["#4e79a7", "#f28e2b"] or
              palette("Teal", 3).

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

        ValueError: a column isn't in data, the columns differ in length, or
            one holds text where numbers are drawn.

    Examples:
        >>> history = pd.DataFrame({"epoch": [1, 2, 3, 4],
        ...                         "loss": [0.9, 0.5, 0.35, 0.3],
        ...                         "val_loss": [0.95, 0.6, 0.5, 0.52]})
        >>> line(history, x="epoch", y=["loss", "val_loss"], title="Training")

        Lines with names of your own:

        >>> line(history, x="epoch", y={"Train": "loss", "Validation": "val_loss"})

        Long data, one line per run:

        >>> runs = pd.DataFrame({"step": [0, 1, 2] * 2,
        ...                      "reward": [0.1, 0.5, 0.7, 0.2, 0.4, 0.8],
        ...                      "run": ["a"] * 3 + ["b"] * 3})
        >>> line(runs, x="step", y="reward", group="run")

        Dates get a time axis:

        >>> prices = pd.DataFrame({"date": pd.date_range("2025-01-01", periods=5),
        ...                        "close": [101, 103, 102, 106, 105]})
        >>> line(prices, x="date", y="close")

        A Series over its index, and a list over 0, 1, 2, ...:

        >>> line(prices.set_index("date")["close"])
        >>> line([0.9, 0.5, 0.35, 0.3])

        One panel per run, on the same scale:

        >>> line(runs, x="step", y="reward", facet="run")

    See Also:
        - bar: the same data as bars, to compare categories.
        - scatter: points, for two variables without an order.
        - Chart: ECharts options written by hand, for charts no template
          draws.
    """
    return _cartesian('line', data, x, y, group, _style(locals()), facet=facet)


def _cartesian(kind: str, data: Any, x: Any, y: Any, group: Any, style: dict[str, Any],
               stack: bool = False, horizontal: bool = False, facet: Any = None) -> Chart:
    table, y = Table.of(data, y)
    _require(kind, y=y)
    if facet is not None:
        if stack:
            raise ValueError('facet= can\'t stack: the panels share one scale, which stacked totals would set.')
        _require_table(kind, table, x, facet)
        ys = [y] if group is not None else list(table.series(y).values())
        count = len(table.resolve(x)) * len(ys)
        return _facet(lambda panel: _cartesian_base(kind, panel, x, y, group, style, stack, horizontal, count),
                      table, facet, style, _drawn(table, x, ys, horizontal), table.name(ys[0]) or 'y', horizontal)
    base = _cartesian_base(kind, table, x, y, group, style, stack, horizontal)
    return _chart(base, len(base['series']), style)


def _cartesian_base(kind: str, table: Table, x: Any, y: Any, group: Any, style: dict[str, Any],
                    stack: bool, horizontal: bool, count: int | None = None) -> dict:
    """The options of a bar or line chart of *count* points, which facet= splits over panels, before the shared keywords."""
    def flip(a, b):  # horizontal charts put categories on the y axis
        return (b, a) if horizontal else (a, b)

    refs = table.series(y) if group is None else {'y': y}
    ys = {name: table.resolve(ref) for name, ref in refs.items()}
    xs = table.resolve(x) if x is not None else Table.index([table.data, *ys.values()])
    if xs is None:
        xs = range(max(map(len, ys.values()), default=0))
    if group is None:
        x_name = table.name(xs if x is None else x) or 'x'
        while x_name in refs:  # a series called x must not replace the categories
            x_name += '_'
        columns = table.columns({x_name: xs, **ys}, plain=True)
        source = {'dataset': {'source': Table.rows(columns)}}
        points = {name: (columns[x_name], columns[name]) for name in refs}
        series = [{'name': name, 'encode': dict(zip('xy', flip(x_name, name)))} for name in refs]
    else:
        names = [str(g) for g in table.resolve(group)]
        columns = table.columns({'x': xs, **ys, 'group': names}, plain=True)
        source, points = {}, {}
        for name, a, b in zip(names, columns['x'], columns['y']):
            categories, heights = points.setdefault(name, ([], []))
            categories.append(a)
            heights.append(b)
        series = [{'name': name, 'data': [*map(list, zip(*flip(*xy)))]} for name, xy in points.items()]
    drawn = {table.name(y) or 'y': columns['y']} if group is not None else {name: columns[name] for name in refs}
    _require_numbers(kind, drawn, 'xAxis' if horizontal else 'yAxis', style['options'])
    if kind == 'bar':
        _reject_repeats(table, x, list(refs.values()), group, points)
    axis = {'type': _axis_type(xs) if kind == 'line' else 'category'}
    own = (style['options'] or {}).get('series') or {}
    # An average line reads the points left, stacked lines need the same ones in each, and dots show every point. On
    # an axis of another type, x may not be spread as it is here.
    whole = any(key in own for key in ('stack', 'markLine', 'markPoint', 'symbol', 'showSymbol', 'connectNulls'))
    whole = whole or 'type' in ((style['options'] or {}).get('xAxis') or {})
    if kind == 'line' and not whole and (count or sum(len(xs_) for xs_, _ in points.values())) > _MANY:
        series = [s | ({'sampling': 'minmax'} if _even(*points[s['name']], axis['type']) else {}) for s in series]
    if axis['type'] != 'category':  # dense numeric or time lines read better without dots and vertical grid
        axis['splitLine'] = {'show': False}
        asked = any(key in own for key in ('symbol', 'showSymbol', 'connectNulls'))  # the user decides the dots
        series = [s | _dots([] if asked else _isolated(*points[s['name']])) for s in series]
    if axis['type'] == 'value':  # x values such as years or epochs: no zero baseline, no thousands separator
        own = (style['options'] or {}).get('xAxis')
        axis |= _fitted(columns['x' if group is not None else x_name], own=own) | {
            'scale': True, 'axisPointer': {'label': {'formatter': JS('function (p) { return String(p.value); }')}}}
    return {
        **source,
        **({'xAxis': {}, 'yAxis': axis | {'inverse': True}} if horizontal else {'xAxis': axis, 'yAxis': {}}),
        'tooltip': {'trigger': 'axis'} | ({'axisPointer': {'type': 'shadow'}} if kind == 'bar' else {}),
        'legend': {'show': len(series) > 1},
        'dataZoom': {'type': 'inside', **({'yAxisIndex': 0} if horizontal else {})},
        'toolbox': merge(_TOOLBOX, {'feature': {'restore': {}}}),  # the way back from a zoom
        'series': [{'type': kind, **s} | ({'stack': 'total'} if stack else {}) for s in series],
    }


def _even(xs: list, ys: list, kind: str) -> bool:
    """Whether a line's points are spread evenly along its *kind* of x axis, from left to right without a gap. ECharts'
    sampling keeps the lowest and highest of each run of rows, so it would bridge gaps, and cut corners
    where a run is wider than a pixel."""
    if None in xs or None in ys:
        return False
    if kind == 'category':
        return True
    marks = [*xs[::max(1, len(xs) // 1000)], xs[-1]]
    if kind == 'time':
        marks = [datetime.datetime.fromisoformat(mark[:19]) for mark in marks]
    steps = [b - a for a, b in zip(marks, marks[1:])]
    nothing, most = marks[0] - marks[0], (marks[-1] - marks[0]) / len(steps) * 3
    return all(nothing <= step <= most for step in steps)


def _isolated(xs: list, ys: list) -> list[int]:
    """The positions of a line's points without a neighbour, which no line reaches."""
    if len(ys) > 1 and None not in xs and None not in ys:
        return []
    drawn = [False, *(x is not None and y is not None for x, y in zip(xs, ys)), False]
    return [i for i, (before, here, after) in enumerate(zip(drawn, drawn[1:], drawn[2:]))
            if here and not before and not after]


def _dots(isolated: list[int]) -> dict[str, Any]:
    """The options that draw a line's dots at its *isolated* points only."""
    if not isolated:
        return {'showSymbol': False}
    return {'showSymbol': True, 'symbol': JS(
        f"(dots => (v, p) => dots.has(p.dataIndex) ? 'circle' : 'none')(new Set({isolated}))")}


def _reject_repeats(table: Table, x: Any, ys: list, group: Any, bars: dict[str, tuple[list, list]]) -> None:
    """Raise when a series of *bars*, as (categories, heights) by name, has two at one category: ECharts
    draws the second over the first. A missing height draws no bar, and a list, such as a pandas
    MultiIndex entry, is always a category of its own."""
    for name, (categories, heights) in bars.items():
        drawn = [c for c, height in zip(categories, heights) if height is not None and not isinstance(c, list)]
        if len(set(drawn)) == len(drawn):
            continue
        seen: set = set()
        repeated = next(c for c in drawn if c in seen or seen.add(c))
        keys = [x] if group is None else [group, x]
        by, columns = (refs[0] if len(refs) == 1 else refs for refs in (keys, ys))
        example = ''
        if table.data is None and x is None and group is None:
            example = ', such as series.groupby(level=0).sum()'
        elif hasattr(table.data, 'groupby') and x is None and group is None:
            example = f', such as df.groupby(level=0)[{columns!r}].sum()'
        elif hasattr(table.data, 'groupby') and all(table.is_column(ref) for ref in [*keys, *ys]):
            example = f', such as df.groupby({by!r}, as_index=False)[{columns!r}].sum()'
        raise ValueError(
            f'{"The index" if x is None else "x"} has {repeated!r} more than once' + (f' in the group {name!r}' if group is not None else '')
            + ', and its bars would cover each other. Aggregate the rows to one per bar first' + example
            + ('.' if group is not None else '; or pass group= to draw a series for each value of another column.'))


def _axis_type(values: Any) -> str:
    dtype = getattr(values, 'dtype', None)
    if getattr(dtype, 'kind', None) == 'M' or str(dtype).startswith('Date'):  # spares boxing every timestamp
        return 'time'
    values = list(values)
    if values and all(_is_number(v) for v in values):
        return 'value'
    if values and all(isinstance(v, datetime.date) or str(getattr(v, 'dtype', '')).startswith('datetime64') for v in values):
        return 'time'
    return 'category'
