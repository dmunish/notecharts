"""bar and line: a category, time or value axis along x, one series per column or per group."""

import datetime
from typing import Any, Literal

from .._merge import merge
from ..chart import Chart
from ..js import JS
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _require
from ._layout import _TOOLBOX, _chart, _drawn, _facet, _require_table, _style
from ._stats import _is_number


def bar(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, facet: Any = None,
    stack: bool = False, horizontal: bool = False,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw bars that compare a value across categories.

    Use it for a total or a count per category. For change over time, use line(); for how one
    variable is distributed, histogram(). Several series stand side by side, or stack. The
    mouse wheel zooms into the categories, and the toolbox's restore button zooms back out.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns, whose columns
            the other data arguments name. Or the values to draw on their own: a Series such as
            df["sales"], an array or a list. Without data, the other arguments are the values
            themselves: lists, arrays or Series.
        x: The categories, one bar or group of bars each, in the order given. Each appears
            once, or once per group: aggregate repeated rows first. By default, the pandas
            index, or 0, 1, 2, ... for data without one.
        y: The bar heights. For several series, side by side: a list of columns, or a dict
            that names each one, {"Sales": "sales_usd", "Costs": "costs_usd"}, which also takes
            values without data.
        group: A column whose values split the data into one series each, named after the
            value: one per region, run or species. Use it when one column says which series a
            row belongs to.
        facet: The column, or the pair of columns, whose values split the data into small
            multiples: one panel for each value, titled with it, in one chart. Use it to see
            whether a pattern holds across regions, runs or species, which one crowded chart
            hides. The panels share their axes, so they compare, and one legend serves them all.
            It needs data and x, and combines with group=, which then draws a series per group
            in every panel. Takes:
            - "region": a panel for each region, in a row of up to three, or wrapped into a
              roughly square block beyond that.
            - ("region", "year"): a grid, (rows, columns), with a row for each region and a
              column for each year, headed by their values. A combination with no rows is left empty.
            - (None, "year"): one row of panels, never wrapped.
            - ("region", None): one column of panels, stacked.
            Panels follow the order the values first appear in, so sort the data to reorder
            them. By default, none.
        stack: Pile the series on top of each other, so each bar's height is the category's
            total.
        horizontal: Lay the bars sideways, first category at the top, which leaves room for
            long labels.
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, sampled to one colour per series, or a
            list of colours, such as palette("Teal", 3, lighten=-0.2). By default, the
            theme's colours. Names are case-insensitive, and "_r" runs one backwards,
            "Viridis_r"; editors complete all 185, and browse_palettes() shows them. Good
            ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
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
        ValueError: a column isn't in data, the columns differ in length, a series would
            have two bars at one category (the message shows how to aggregate them), or
            stack=True is combined with facet, whose panels share one scale.

    Examples:
        >>> week = pd.DataFrame({"day": ["Mon", "Tue", "Wed"], "sales": [120, 200, 150],
        ...                      "costs": [90, 110, 120]})
        >>> bar(week, x="day", y="sales")

        A Series over its index, such as the counts of each value in a column:

        >>> bar(pd.Series(["cat", "dog", "cat"]).value_counts())

        Two series side by side, then stacked into totals:

        >>> bar(week, x="day", y=["sales", "costs"])
        >>> bar(week, x="day", y=["sales", "costs"], stack=True)

        Values without a DataFrame, laid sideways:

        >>> bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150], horizontal=True)

        Labels on every bar and a named axis, with ECharts options:

        >>> bar(week, x="day", y="sales", options={
        ...     "series": {"label": {"show": True, "position": "top"}},
        ...     "yAxis": {"name": "USD"},
        ... })

        Rows that repeat a category, aggregated to one bar each first:

        >>> tips = pd.DataFrame({"day": ["Mon", "Mon", "Tue"], "tip": [5, 3, 2]})
        >>> bar(tips.groupby("day", as_index=False)["tip"].sum(), x="day", y="tip")

        One panel per team, on the same scale:

        >>> teams = pd.DataFrame({"quarter": ["Q1", "Q2", "Q3"] * 2, "sales": [4, 6, 5, 2, 3, 7],
        ...                       "team": ["red"] * 3 + ["blue"] * 3})
        >>> bar(teams, x="quarter", y="sales", facet="team")

        A grid, a row for each team and a column for each year:

        >>> teams["year"] = [2024] * 6
        >>> teams = pd.concat([teams, teams.assign(year=2025, sales=teams.sales + 1)])
        >>> bar(teams, x="quarter", y="sales", facet=("team", "year"))

    See Also:
        line: the same data as lines, for change over time.
        histogram: bars of how one variable is distributed, binned for you.
        Chart: the ECharts options written by hand.
    """
    return _cartesian('bar', data, x, y, group, _style(locals()), stack=stack, horizontal=horizontal, facet=facet)


def line(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, facet: Any = None,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw lines that show how values change: over time, over training epochs, or along x.

    The x axis follows the data: numbers get a numeric axis that starts at the data, dates a
    time axis, and anything else categories in the order given, pandas periods included: call
    to_timestamp() on them for a time axis. On numeric and time axes the lines drop their dots
    and vertical gridlines, which would crowd dense data; only a point with no neighbour to draw
    a line to keeps its dot. Hovering shows every series' value at that x. The mouse wheel
    zooms into the x axis, and the toolbox's restore button zooms back out.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns, whose columns
            the other data arguments name. Or the values to draw on their own: a Series such as
            df["sales"], an array or a list. Without data, the other arguments are the values
            themselves: lists, arrays or Series.
        x: The x values: numbers, dates or categories. By default, the pandas index, or 0, 1,
            2, ... for data without one.
        y: The y values. For several series: a list of columns, or a dict that names each
            one, {"Train": "loss", "Validation": "val_loss"}, which also takes values without
            data. Missing values (None, NaN) break the line, and a value between two of them
            is a dot.
        group: A column whose values split the data into one series each, named after the
            value: one per region, run or species. Use it when one column says which series a
            row belongs to.
        facet: The column, or the pair of columns, whose values split the data into small
            multiples: one panel for each value, titled with it, in one chart. Use it to see
            whether a pattern holds across regions, runs or species, which one crowded chart
            hides. The panels share their axes, so they compare, and one legend serves them all.
            It needs data and x, and combines with group=, which then draws a series per group
            in every panel. Takes:
            - "region": a panel for each region, in a row of up to three, or wrapped into a
              roughly square block beyond that.
            - ("region", "year"): a grid, (rows, columns), with a row for each region and a
              column for each year, headed by their values. A combination with no rows is left empty.
            - (None, "year"): one row of panels, never wrapped.
            - ("region", None): one column of panels, stacked.
            Panels follow the order the values first appear in, so sort the data to reorder
            them. By default, none.
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, sampled to one colour per series, or a
            list of colours, such as palette("Teal", 3, lighten=-0.2). By default, the
            theme's colours. Names are case-insensitive, and "_r" runs one backwards,
            "Viridis_r"; editors complete all 185, and browse_palettes() shows them. Good
            ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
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
        ValueError: a column isn't in data, or the columns differ in length.

    Examples:
        >>> history = pd.DataFrame({"epoch": [1, 2, 3, 4], "loss": [0.9, 0.5, 0.35, 0.3],
        ...                         "val_loss": [0.95, 0.6, 0.5, 0.52]})
        >>> line(history, x="epoch", y=["loss", "val_loss"], title="Training")

        Named series:

        >>> line(history, x="epoch", y={"Train": "loss", "Validation": "val_loss"})

        Long data, one line per run:

        >>> runs = pd.DataFrame({"step": [0, 1, 2] * 2, "reward": [0.1, 0.5, 0.7, 0.2, 0.4, 0.8],
        ...                      "run": ["a"] * 3 + ["b"] * 3})
        >>> line(runs, x="step", y="reward", group="run")

        Dates get a time axis:

        >>> prices = pd.DataFrame({"date": pd.date_range("2025-01-01", periods=5),
        ...                        "close": [101, 103, 102, 106, 105]})
        >>> line(prices, x="date", y="close")

        A Series over its index, and a list over 0, 1, 2, ...:

        >>> line(prices.set_index("date")["close"])
        >>> line([0.9, 0.5, 0.35, 0.3])

        One panel per region, on the same scale:

        >>> sales = pd.DataFrame({"week": [1, 2, 3] * 2, "units": [4, 6, 5, 2, 3, 7],
        ...                       "region": ["north"] * 3 + ["south"] * 3})
        >>> line(sales, x="week", y="units", facet="region")

        A grid, a row for each region and a column for each year:

        >>> sales["year"] = [2024] * 6
        >>> sales = pd.concat([sales, sales.assign(year=2025, units=sales.units + 1)])
        >>> line(sales, x="week", y="units", facet=("region", "year"))

        Always one row of panels, however many values:

        >>> line(sales, x="week", y="units", facet=(None, "region"))

    See Also:
        bar: the same data as bars, to compare categories.
        scatter: points, for two variables without an order.
        Chart: the ECharts options written by hand.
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
        return _facet(lambda panel: _cartesian_base(kind, panel, x, y, group, style, stack, horizontal),
                      table, facet, style, _drawn(table, x, ys, horizontal), table.name(ys[0]) or 'y', horizontal)
    base = _cartesian_base(kind, table, x, y, group, style, stack, horizontal)
    return _chart(base, len(base['series']), style)


def _cartesian_base(kind: str, table: Table, x: Any, y: Any, group: Any, style: dict[str, Any],
                    stack: bool, horizontal: bool) -> dict:
    """The options of a bar or line chart, before the shared keywords."""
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
    if kind == 'bar':
        _reject_repeats(table, x, list(refs.values()), group, points)
    axis = {'type': _axis_type(xs) if kind == 'line' else 'category'}
    if axis['type'] != 'category':  # dense numeric or time lines read better without dots and vertical grid
        axis['splitLine'] = {'show': False}
        own = (style['options'] or {}).get('series') or {}
        asked = any(key in own for key in ('symbol', 'showSymbol', 'connectNulls'))  # the user decides the dots
        series = [s | _dots([] if asked else _isolated(*points[s['name']])) for s in series]
    if axis['type'] == 'value':  # x values such as years or epochs: no zero baseline, no thousands separator
        axis |= {'scale': True, 'axisLabel': {'formatter': JS('function (v) { return String(v); }')},
                 'axisPointer': {'label': {'formatter': JS('function (p) { return String(p.value); }')}}}
    return {
        **source,
        **({'xAxis': {}, 'yAxis': axis | {'inverse': True}} if horizontal else {'xAxis': axis, 'yAxis': {}}),
        'tooltip': {'trigger': 'axis'} | ({'axisPointer': {'type': 'shadow'}} if kind == 'bar' else {}),
        'legend': {'show': len(series) > 1},
        'dataZoom': {'type': 'inside', **({'yAxisIndex': 0} if horizontal else {})},
        'toolbox': merge(_TOOLBOX, {'feature': {'restore': {}}}),  # the way back from a zoom
        'series': [{'type': kind, **s} | ({'stack': 'total'} if stack else {}) for s in series],
    }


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
