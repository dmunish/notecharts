"""Charts made from a DataFrame in one call: bar, line, scatter, histogram, boxplot, heatmap, pie
and radar. Each builds ordinary ECharts options, which chart.options shows, to read and adapt."""

import bisect
import datetime
import decimal
import math
import numbers
from typing import Any, Literal

from ._merge import merge
from .chart import Chart, defaults
from .js import JS, to_plain
from .option import Option
from .palette import PaletteName
from .palette import palette as sample
from .themes import THEMES, ThemeName

_TOOLBOX = {'feature': {'saveAsImage': {}}}
# A diverging scale's ends; its middle is the theme's surface, so values near zero recede on any look.
_DIVERGING = sample('RdBu', 2, reverse=True)
_MAX_LABELLED_CELLS = 200
_NUMBERS = (numbers.Real, decimal.Decimal)
_MAX_LISTED = 20  # column names in an error
STYLE_KEYWORDS = ('title', 'palette', 'options', 'theme', 'width', 'height')

# Rounds to 2 decimals; adding 0 turns the -0 that rounding leaves on tiny negatives into 0.
_NUMBER = JS("function (v) { return v == null ? '' : (Math.round(v * 100) / 100 + 0).toLocaleString(); }")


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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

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


def scatter(
    data: Any = None, x: Any = None, y: Any = None, *, z: Any = None, group: Any = None, facet: Any = None,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw points that show how two variables relate, or three in 3D.

    The axes fit the data rather than starting at zero. With z, the points are drawn in 3D
    with ECharts-GL, which loads by itself (640 KB): drag to rotate, scroll to zoom.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns. With it, the
            other data arguments name its columns; without it, they are the values themselves:
            lists, arrays or Series.
        x: The horizontal positions.
        y: The vertical positions.
        z: The depth positions, for a 3D scatter.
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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data, or the columns differ in length.

    Examples:
        >>> penguins = pd.DataFrame({
        ...     "species": ["Adelie", "Adelie", "Gentoo", "Gentoo", "Chinstrap", "Chinstrap"],
        ...     "bill": [39.1, 40.3, 47.5, 49.1, 49.5, 50.2],
        ...     "mass": [3750, 3800, 5200, 5100, 3650, 3800],
        ... })
        >>> scatter(penguins, x="bill", y="mass")

        One colour per species:

        >>> scatter(penguins, x="bill", y="mass", group="species")

        In 3D:

        >>> scatter(x=[1, 2, 3, 4], y=[2, 1, 4, 3], z=[3, 4, 1, 2])

        One panel per species, on the same axes:

        >>> birds = pd.DataFrame({"bill": [39, 41, 47, 49, 38, 50], "mass": [3700, 3900, 5100, 5300, 3600, 5200],
        ...                       "species": ["Adelie", "Adelie", "Gentoo", "Gentoo", "Adelie", "Gentoo"]})
        >>> scatter(birds, x="bill", y="mass", facet="species")

        A grid, a row for each species and a column for each sex:

        >>> birds["sex"] = ["f", "m", "f", "m", "m", "f"]
        >>> scatter(birds, x="bill", y="mass", facet=("species", "sex"))

    See Also:
        line: for y that changes along an ordered x.
        Chart: the ECharts options written by hand.
    """
    style = _style(locals())
    _require('scatter', x=x, y=y)
    if facet is not None:
        if z is not None:
            raise ValueError('facet= draws 2D panels, so it can\'t take z.')
        _require_table('scatter', data, x, facet)
        return _facet(lambda panel: _scatter_base(panel, x, y, z, group), data, facet, style,
                      _drawn(data, x, [y], False), _name(data, y) or 'y')
    base = _scatter_base(data, x, y, z, group)
    return _chart(base, len(base['series']), style)


def _scatter_base(data: Any, x: Any, y: Any, z: Any, group: Any) -> dict:
    """The options of a scatter chart, before the shared keywords."""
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
    return {**base, 'tooltip': {}, 'legend': {'show': len(series) > 1}, 'toolbox': _TOOLBOX, 'series': series}


def histogram(
    data: Any = None, x: Any = None, *, group: Any = None, facet: Any = None, bins: int | list = 20,
    normalize: bool = False, title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw how one variable's values are distributed, as counts in bins.

    Each bin holds the values from its left edge up to its right edge, the last bin both edges
    included. Hovering a bar shows its range and count. With group=, the groups' histograms
    overlap, translucent, on the same bins, which suits two or three groups, such as the
    classes of a model's predictions; for more, use boxplot(), which sets them side by side.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns, whose columns
            the other data arguments name. Or the values to draw on their own: a Series such as
            df["sales"], an array or a list. Without data, the other arguments are the values
            themselves: lists, arrays or Series.
        x: The values to count, whose name labels the axis. Missing values (None, NaN) are left
            out.
        group: A column whose values split the data into one histogram each, named after the
            value, such as a label or a treatment. All of them share the same bins, made from
            every value, so their bars line up.
        facet: The column, or the pair of columns, whose values split the data into one
            histogram each, side by side: one panel for each value, titled with it. Use it to
            see whether a distribution changes across classes, runs or years, when group=
            would pile the bars up. Every panel uses the same bins, made from every value, and
            the same count axis, so they compare; the axis's name is left off the panels. It
            needs data, and combines with group=, which then overlaps its histograms in every
            panel.
            Takes:
            - "region": a panel for each region, in a row of up to three, or wrapped into a
              roughly square block beyond that.
            - ("region", "year"): a grid, (rows, columns), with a row for each region and a
              column for each year, headed by their values. A combination with no rows is left empty.
            - (None, "year"): one row of panels, never wrapped.
            - ("region", None): one column of panels, stacked.
            Panels follow the order the values first appear in, so sort the data to reorder
            them. By default, none.
        bins: The number of equal-width bins between the smallest and largest value, or the
            bin edges: [0, 10, 50, 100]. Values outside the edges are left out.
        normalize: Draw each bin's share of its group's values instead of its count, so groups
            of different sizes compare. With bins of unequal widths, a wide bin holds more
            values for its width alone, so each share is divided by its bin's width instead
            (a density, as numpy's density=True): then the bars' areas are the shares.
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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data.

    Examples:
        >>> scores = pd.DataFrame({"score": [52, 61, 64, 68, 70, 71, 75, 78, 83, 91]})
        >>> histogram(scores, x="score", bins=5)

        A column, an array or a list on its own:

        >>> histogram(scores["score"], bins=5)

        Bins of your own:

        >>> histogram(scores, x="score", bins=[50, 60, 70, 80, 90, 100])

        Two groups on the same bins, as shares, so their sizes don't matter:

        >>> exams = pd.DataFrame({"score": [52, 61, 64, 68, 70, 71, 75, 78, 83, 91, 58, 66, 73],
        ...                       "class": ["A"] * 10 + ["B"] * 3})
        >>> histogram(exams, x="score", group="class", bins=5, normalize=True)

        One histogram per class, on the same bins and axis:

        >>> histogram(exams, x="score", facet="class", bins=5)

    See Also:
        boxplot: the distributions of several groups side by side.
        bar: values per category, already counted.
    """
    style = _style(locals())
    data, x = _values(data, x)
    _require('histogram', x=x)
    if facet is not None:
        _require_table('histogram', data, x, facet)
        values = sorted(v for v in to_plain(_resolve(data, x)) if _is_number(v))
        edges = list(bins) if not isinstance(bins, int) else _even_edges(values, bins)
        heights = lambda panels: {'yAxis': [[0, max((r[2] for p in panels for s in p['series'] for r in s['data']), default=1)]]}
        return _facet(lambda panel: _histogram_base(panel, x, group, edges, normalize), data, facet, style, heights,
                      _name(data, x) or 'count')
    base = _histogram_base(data, x, group, bins, normalize)
    return _chart(base, len(base['series']), style)


def _histogram_base(data: Any, x: Any, group: Any, bins: int | list, normalize: bool) -> dict:
    names = None if group is None else [str(g) for g in _resolve(data, group)]
    columns = _columns(data, {'x': x} | ({'group': names} if names else {}), plain=True)
    groups: dict[Any, list] = {}
    for i, v in enumerate(columns['x']):
        if _is_number(v):
            groups.setdefault(names[i] if names else None, []).append(v)
    values = sorted(v for vs in groups.values() for v in vs)
    edges = list(bins) if not isinstance(bins, int) else _even_edges(values, bins)
    widths = [hi - lo for lo, hi in zip(edges, edges[1:])]
    density = normalize and max(widths) - min(widths) > 1e-9 * (edges[-1] - edges[0])
    name = _name(data, x)
    series = []
    for key, vs in (groups or {None: []}).items():
        counts = [0] * len(widths)
        for v in vs:
            if edges[0] <= v <= edges[-1]:
                counts[min(bisect.bisect_right(edges, v) - 1, len(counts) - 1)] += 1
        heights = [n / (len(vs) or 1) / (w if density else 1) for n, w in zip(counts, widths)] if normalize else counts
        series.append({
            'type': 'custom', 'name': key if names else name or 'count',
            'data': [[lo, hi, h] for lo, hi, h in zip(edges, edges[1:], heights)],
            'encode': {'x': [0, 1], 'y': 2},
            # Bars span their bin exactly, with a 1px gap; ECharts has no histogram series.
            'renderItem': JS(
                "function (params, api) {"
                " var a = api.coord([api.value(0), api.value(2)]), b = api.coord([api.value(1), 0]);"
                " return {type: 'rect', shape: {x: a[0] + 0.5, y: a[1], width: Math.max(b[0] - a[0] - 1, 0),"
                " height: b[1] - a[1]}, style: api.style()}; }"),
        } | ({'itemStyle': {'opacity': 0.55}} if len(groups) > 1 else {}))
    height = ("(p.value[2] * 100).toLocaleString(undefined, {maximumFractionDigits: 1}) + '%'" if normalize and not density
              else 'f(p.value[2])')
    return {
        # The axis ends on the outer bin edges, which ECharts labels in full: round them like the ticks.
        'xAxis': {'type': 'value', 'min': edges[0], 'max': edges[-1], 'splitLine': {'show': False},
                  'axisLabel': {'formatter': _NUMBER, 'hideOverlap': True}}
                 | ({'name': name, 'nameLocation': 'middle', 'nameGap': 36} if name else {}),
        'yAxis': {'type': 'value'} | ({'axisLabel': {'formatter': JS("function (v) { return Math.round(v * 100) + '%'; }")}}
                                      if normalize and not density else {}),
        'tooltip': {'trigger': 'item', 'formatter': JS(
            "function (p) { var f = function (v) { return v.toLocaleString(undefined, {maximumFractionDigits: 3}); };"
            + (" return p.marker + p.seriesName + '<br>' +" if names else " return")
            + f" f(p.value[0]) + ' – ' + f(p.value[1]) + '<br><b>' + {height} + '</b>'; }}")},
        # The axis name sits under the labels, where looks with a bottom legend put it: keep it in the grid.
        **({'grid': {'outerBoundsContain': 'all'}} if name else {}),
        'legend': {'show': len(series) > 1},
        'toolbox': _TOOLBOX,
        'series': series,
    }


def boxplot(
    data: Any = None, x: Any = None, y: Any = None, *, facet: Any = None,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw box-and-whisker plots that compare the distributions of several groups.

    Each box spans the middle half of the values, from the first to the third quartile, with a
    line at the median; quartiles interpolate linearly, as numpy's do. The whiskers reach the
    furthest values within 1.5 times the box's height, and values beyond them are drawn as
    outliers. Missing values (None, NaN) are left out, and a group with no others keeps an
    empty slot.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns, whose columns
            the other data arguments name. Or the values to draw on their own: a Series such as
            df["sales"], an array or a list. Without data, the other arguments are the values
            themselves: lists, arrays or Series.
        x: The groups: one box per value, in order of first appearance. Without it, one box
            per y column.
        y: The values. With x, one column, split into the groups. Without x, a column for a
            single box, a list of columns for a box each, or a dict that names each box,
            {"Before": "score_before", "After": "score_after"}.
        facet: The column, or the pair of columns, whose values split the data into one
            boxplot each, side by side: one panel for each value, titled with it. Use it to
            compare how groups differ across classes, runs or years. Every panel shows every
            group, in the same order, and the same value axis, so boxes compare; a group a
            panel has no values for keeps an empty slot. It needs data.
            Takes:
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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data, or the columns differ in length.

    Examples:
        >>> penguins = pd.DataFrame({
        ...     "species": ["Adelie"] * 4 + ["Gentoo"] * 4,
        ...     "mass": [3700, 3800, 3450, 4100, 5200, 5100, 4850, 5650],
        ... })
        >>> boxplot(penguins, x="species", y="mass")

        One box per column:

        >>> tests = pd.DataFrame({"before": [61, 70, 64, 72, 58], "after": [68, 75, 70, 80, 66]})
        >>> boxplot(tests, y=["before", "after"])

        One panel per island, each with a box per species, on one value axis:

        >>> pens = pd.DataFrame({"species": ["Adelie", "Gentoo"] * 4, "island": ["Dream"] * 4 + ["Biscoe"] * 4,
        ...                      "mass": [3700, 5200, 3800, 5100, 3450, 4850, 4100, 5650]})
        >>> boxplot(pens, x="species", y="mass", facet="island")

    See Also:
        histogram: one distribution in detail.
    """
    style = _style(locals())
    data, y = _values(data, y)
    _require('boxplot', y=y)
    if facet is not None:
        _require_table('boxplot', data, x, facet, need_x=False)
        order = _unique(str(g) for g in to_plain(_resolve(data, x))) if x is not None else None
        refs = [y] if x is not None else list(_series(data, y).values())
        drawn = {'yAxis': [to_plain(_resolve(data, ref)) for ref in refs]}
        return _facet(lambda panel: _boxplot_base(panel, x, y, order), data, facet, style, drawn, legend=False, colors=1)
    return _chart(_boxplot_base(data, x, y, None), 1, style)


def _boxplot_base(data: Any, x: Any, y: Any, order: list[str] | None) -> dict:
    if x is not None:
        columns = _columns(data, {'group': x, 'y': y})
        groups: dict[str, list] = {g: [] for g in order or []}
        for g, v in zip(columns['group'], columns['y']):
            groups.setdefault(str(g), []).append(v)
    else:
        groups = _columns(data, _series(data, y))
    boxes, outliers = [], []
    for name, values in groups.items():
        values = sorted(v for v in to_plain(values) if _is_number(v))  # plain: Decimals don't mix with floats
        if not values:  # an empty slot, so the group doesn't vanish
            boxes.append([None] * 5)
            continue
        q1, median, q3 = (_quantile(values, q) for q in (0.25, 0.5, 0.75))
        low, high = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        inside = [v for v in values if low <= v <= high]
        boxes.append([inside[0], q1, median, q3, inside[-1]])
        outliers += [[name, v] for v in values if not low <= v <= high]
    return {
        'xAxis': {'type': 'category', 'data': list(groups)},
        'yAxis': {'type': 'value', 'scale': True},
        'tooltip': {'trigger': 'item'},
        'toolbox': _TOOLBOX,
        'series': [
            {'type': 'boxplot', 'name': 'box', 'data': boxes},
            {'type': 'scatter', 'name': 'outliers', 'data': outliers, 'symbolSize': 6,
             'itemStyle': {'color': '#9ca3af'}},
        ],
    }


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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data, the columns differ in length, or data on its own
            isn't a matrix.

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
        columns = _columns(data, {'x': x, 'y': y, 'value': value})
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
        scale = {'inRange': {'color': sample([_DIVERGING[0], _surface(theme), _DIVERGING[1]], 7)}}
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


def pie(
    data: Any = None, names: Any = None, values: Any = None, *,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw slices that show the parts of a whole.

    A pie reads well with a few slices of clearly different sizes. To compare similar sizes,
    or more than about six parts, bar() reads more accurately. Hovering a slice shows its value
    and percentage, and the legend lists the slices.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns, whose columns
            the other data arguments name. Or the values to draw on their own: a Series such as
            df["sales"], an array or a list. Without data, the other arguments are the values
            themselves: lists, arrays or Series.
        names: The slice labels. By default, the pandas index of the sizes, as value_counts()
            makes it.
        values: The slice sizes; or, on its own, a dict of {label: size}, which data takes too.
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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data, or the columns differ in length.

    Examples:
        >>> pie({"Yes": 62, "No": 30, "Unsure": 8})

        How often each value occurs in a column:

        >>> pie(pd.Series(["Yes", "No", "Yes"]).value_counts())

        From a DataFrame:

        >>> answers = pd.DataFrame({"answer": ["Yes", "No", "Unsure"], "count": [62, 30, 8]})
        >>> pie(answers, names="answer", values="count", title="Would you recommend us?")

    See Also:
        bar: sizes compared side by side, more accurately.
    """
    style = _style(locals())
    if values is None and isinstance(data, dict) and all(isinstance(v, _NUMBERS) for v in data.values()):
        data, values = None, data
    data, values = _values(data, values)
    if isinstance(values, dict):
        names, values = list(values), list(values.values())
    _require('pie', values=values)
    values = _resolve(data, values)
    if names is None:
        names = _index([values])
    columns = _columns(data, {'name': names, 'value': values})
    if names is not None:  # ECharts names slices by strings and numbers only, and leaves True and False blank
        columns['name'] = [str(name) for name in columns['name']]
    encode = {'value': 'value'} | ({'itemName': 'name'} if names is not None else {})
    return _chart({
        'dataset': {'source': _rows(columns)},
        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
        'legend': {},
        'toolbox': _TOOLBOX,
        'series': [{'type': 'pie', 'encode': encode}],
    }, len(columns['value']), style)


def radar(
    data: Any = None, *, axes: list | None = None, names: Any = None, values: dict | None = None,
    max: float | list | dict | None = None,
    title: str | None = None, palette: PaletteName | str | list[str] | None = None,
    options: Option | dict[str, Any] | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None, height: str | int | None = None,
) -> Chart:
    """Draw one polygon per item over several measures, to compare a few items' profiles.

    Each row of data is a polygon and each axis a measure. It reads best with up to about five
    items and measures on a similar scale; set max to put the measures on one.

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns. With it, the
            other data arguments name its columns; without it, they are the values themselves:
            lists, arrays or Series.
        axes: The columns to use as axes, in order. Default: every column except names.
        names: The column that names each polygon. Default: "Series 1", "Series 2", ...
        values: Instead of data: a dict of {polygon name: [value per axis]}, with axes naming
            the axes.
        max: Each axis's maximum: one number for all, a list in axis order, or a dict of
            {axis: maximum}. By default, ECharts chooses each from the data.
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
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data.

    Examples:
        >>> players = pd.DataFrame({"player": ["Ana", "Ben"], "speed": [7, 6], "power": [5, 8],
        ...                         "skill": [9, 4]})
        >>> radar(players, names="player", max=10)

        Without a DataFrame:

        >>> radar(axes=["speed", "power", "skill"], values={"Ana": [7, 5, 9], "Ben": [6, 8, 4]}, max=10)

    See Also:
        bar: the same values grouped by measure, easier to read exactly.
    """
    style = _style(locals())
    if data is not None and values is None:
        rows = _rows(_columns(data, {str(name): name for name in axes or getattr(data, 'columns', data) if name != names}))
        axes = list(rows[0]) if rows else []
        labels = _columns(data, {'name': names})['name'] if names is not None else [f'Series {i + 1}' for i in range(len(rows))]
        values = {str(label): list(row.values()) for label, row in zip(labels, rows)}
    else:
        _require('radar', axes=axes, values=values)
    if isinstance(max, dict):
        limits = {str(axis): limit for axis, limit in max.items()}
        limits = [limits.get(str(axis)) for axis in axes]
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


def _style(arguments: dict[str, Any]) -> dict[str, Any]:
    """The shared keywords from a template's arguments, which are its ``locals()`` on entry."""
    return {name: arguments[name] for name in STYLE_KEYWORDS}


def _cartesian(kind: str, data: Any, x: Any, y: Any, group: Any, style: dict[str, Any],
               stack: bool = False, horizontal: bool = False, facet: Any = None) -> Chart:
    data, y = _values(data, y)
    _require(kind, y=y)
    if facet is not None:
        if stack:
            raise ValueError('facet= can\'t stack: the panels share one scale, which stacked totals would set.')
        _require_table(kind, data, x, facet)
        ys = [y] if group is not None else list(_series(data, y).values())
        return _facet(lambda panel: _cartesian_base(kind, panel, x, y, group, style, stack, horizontal),
                      data, facet, style, _drawn(data, x, ys, horizontal), _name(data, ys[0]) or 'y', horizontal)
    base = _cartesian_base(kind, data, x, y, group, style, stack, horizontal)
    return _chart(base, len(base['series']), style)


def _cartesian_base(kind: str, data: Any, x: Any, y: Any, group: Any, style: dict[str, Any],
                    stack: bool, horizontal: bool) -> dict:
    """The options of a bar or line chart, before the shared keywords."""
    def flip(a, b):  # horizontal charts put categories on the y axis
        return (b, a) if horizontal else (a, b)

    refs = _series(data, y) if group is None else {'y': y}
    ys = {name: _resolve(data, ref) for name, ref in refs.items()}
    xs = _resolve(data, x) if x is not None else _index([data, *ys.values()])
    if xs is None:
        xs = range(max(map(len, ys.values()), default=0))
    if group is None:
        x_name = _name(data, xs if x is None else x) or 'x'
        while x_name in refs:  # a series called x must not replace the categories
            x_name += '_'
        columns = _columns(data, {x_name: xs, **ys}, plain=True)
        source = {'dataset': {'source': _rows(columns)}}
        points = {name: (columns[x_name], columns[name]) for name in refs}
        series = [{'name': name, 'encode': dict(zip('xy', flip(x_name, name)))} for name in refs]
    else:
        names = [str(g) for g in _resolve(data, group)]
        columns = _columns(data, {'x': xs, **ys, 'group': names}, plain=True)
        source, points = {}, {}
        for name, a, b in zip(names, columns['x'], columns['y']):
            categories, heights = points.setdefault(name, ([], []))
            categories.append(a)
            heights.append(b)
        series = [{'name': name, 'data': [*map(list, zip(*flip(*xy)))]} for name, xy in points.items()]
    if kind == 'bar':
        _reject_repeats(data, x, list(refs.values()), group, points)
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


def _reject_repeats(data: Any, x: Any, ys: list, group: Any, bars: dict[str, tuple[list, list]]) -> None:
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
        if data is None and x is None and group is None:
            example = ', such as series.groupby(level=0).sum()'
        elif hasattr(data, 'groupby') and x is None and group is None:
            example = f', such as df.groupby(level=0)[{columns!r}].sum()'
        elif hasattr(data, 'groupby') and all(_names_column(data, ref) for ref in [*keys, *ys]):
            example = f', such as df.groupby({by!r}, as_index=False)[{columns!r}].sum()'
        raise ValueError(
            f'{"The index" if x is None else "x"} has {repeated!r} more than once' + (f' in the group {name!r}' if group is not None else '')
            + ', and its bars would cover each other. Aggregate the rows to one per bar first' + example
            + ('.' if group is not None else '; or pass group= to draw a series for each value of another column.'))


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


def _drawn(data: Any, x: Any, ys: list, horizontal: bool) -> dict[str, list]:
    """What each axis of a cartesian facet shows: the *x* values along one and the *ys* along the other."""
    x_values, y_values = [to_plain(_resolve(data, x))], [to_plain(_resolve(data, ref)) for ref in ys]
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


def _require_table(template: str, data: Any, x: Any, facet: Any, need_x: bool = True) -> None:
    """Raise when facet= can't split *data*: it needs columns to take the panels' rows from."""
    refs = [ref for ref in _facet_refs(facet)[:2] if ref is not None]
    if not (hasattr(data, 'columns') or isinstance(data, dict)):
        raise TypeError(f'{template}() with facet= needs data, a DataFrame or a dict of columns, to split into panels.')
    if need_x and (x is None or not _names_column(data, x)):
        raise TypeError(f'{template}() with facet= needs x, the name of a column in data.')
    if not all(_names_column(data, ref) for ref in refs):
        raise ValueError('facet= is the name of a column in data (or a pair of them): each value gets a panel.')


def _take(data: Any, rows: list[int]) -> Any:
    """The rows at positions *rows* of a DataFrame or a dict of columns."""
    if hasattr(data, 'iloc'):
        return data.iloc[rows]
    if hasattr(data, 'columns'):  # polars
        return data[rows]
    return {name: [list(column)[i] for i in rows] for name, column in data.items()}


def _nice(low: float, high: float, scale: bool) -> tuple[float, float, float]:
    """Round bounds and a tick step, about five ticks apart, that hold [low, high], and zero unless *scale*."""
    if not scale:
        low, high = min(low, 0), max(high, 0)
    if low == high:
        high = low + 1
    raw = (high - low) / 5
    unit = 10 ** math.floor(math.log10(raw))
    step = unit * next(m for m in (1, 2, 5, 10) if raw / unit <= m)

    def tidy(v: float) -> float:
        v = round(v, 10)
        return int(v) if v == int(v) else v
    return tidy(math.floor(low / step) * step), tidy(math.ceil(high / step) * step), tidy(step)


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


def _facet(build: Any, data: Any, facet: Any, style: dict[str, Any], drawn: Any, fallback: str = 'y',
           horizontal: bool = False, legend: bool = True, colors: int | None = None) -> Chart:
    """Small multiples: *build* makes the options of one panel from that panel's rows, and the panels go
    into the cells of one matrix. A name wraps its values, in the order they first appear; a pair of names
    is a grid, headed by its values, with a panel only where rows exist. The panels share their axes
    (scales, categories), so they compare, and one legend. *drawn* holds what each axis shows, as lists of
    values, or is a function of the built panels that returns it; an axis it leaves out keeps the panels' own.
    *fallback* names an unnamed series, and *legend* and *colors* let a template with fixed series names
    (a box and its outliers) keep the legend off and one colour."""
    row_ref, col_ref, wrap = _facet_refs(facet)
    keys = {side: to_plain(_resolve(data, ref)) if ref is not None else None for side, ref in (('row', row_ref), ('col', col_ref))}
    size = len(next(k for k in keys.values() if k is not None))
    cells: dict[tuple, list[int]] = {}
    for i in range(size):
        cells.setdefault((keys['row'][i] if keys['row'] else None, keys['col'][i] if keys['col'] else None), []).append(i)
    row_order, col_order = (_unique(r for r, _ in cells), _unique(c for _, c in cells))
    cells = {(r, c): cells[r, c] for r in row_order for c in col_order if (r, c) in cells}
    panels = [build(_take(data, positions)) for positions in cells.values()]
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
    theme = defaults().replace(theme=style['theme']).theme
    theme = THEMES.get(theme, {}) if isinstance(theme, str) else theme
    bands = (theme.get('grid') if isinstance(theme, dict) else None) or {}
    legend = legend and len(names) > 1
    placed = ((theme.get('legend') if isinstance(theme, dict) else None) or {}).get('top')
    above = isinstance(placed, (int, float))
    title = style['title'] is not None
    # A look that puts its legend above the plot keeps room for it in the top band: use it only when a legend shows.
    top = bands.get('top', 72) if (legend and above) or (title and not above) else placed if title else 40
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
            'bottom': bands.get('bottom', 56) if legend and not above else 8,
            'left': bands.get('left', 24), 'right': bands.get('right', 24),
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


def _surface(theme: ThemeName | dict) -> str:
    """The background colour of a theme given by name or as an object; white when it doesn't say."""
    theme = defaults().replace(theme=theme).theme
    theme = THEMES.get(theme, theme) if isinstance(theme, str) else theme
    return theme.get('backgroundColor', '#ffffff') if isinstance(theme, dict) else '#ffffff'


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


def _is_number(v: Any) -> bool:
    return isinstance(v, _NUMBERS) and not isinstance(v, bool) and v == v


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


def _require(template: str, **arguments: Any) -> None:
    """Raise when an argument the template can't do without is left out."""
    if missing := [name for name, value in arguments.items() if value is None]:
        raise TypeError(f'{template}() needs {" and ".join(missing)}: the name of a column in data, or the values themselves.')


def _values(data: Any, values: Any) -> tuple[Any, Any]:
    """*data* and the values a template draws from it. A Series, array or list given as *data* is those
    values itself, recognised by its type: it has one dimension, where a table has two."""
    if values is None and (isinstance(data, (list, tuple, range)) or len(getattr(data, 'shape', ())) == 1):
        return None, data
    return data, values


def _names_column(data: Any, ref: Any) -> bool:
    """Whether a reference is a column's name, as any single value is when there is data: "sales", 0, 2024."""
    return data is not None and (isinstance(ref, str) or not hasattr(ref, '__iter__'))


def _name(data: Any, ref: Any) -> str | None:
    """What a reference is called: its column's name, or its own when it is a Series that has one."""
    name = ref if _names_column(data, ref) else getattr(ref, 'name', None)
    return None if name is None or name == '' else str(name)


def _index(columns: list) -> Any:
    """The pandas index that *columns* share, as a Series named as reset_index() would, or None when
    none of them has one."""
    indexes = [column.index for column in columns if hasattr(column, 'iloc')]  # a DataFrame or a Series
    if any(not index.equals(indexes[0]) for index in indexes):
        raise ValueError('The Series have different indexes, so their values have no x in common: pass x=.')
    if not indexes:
        return None
    return indexes[0].to_series(name='index' if indexes[0].name is None else indexes[0].name)


def _series(data: Any, y: Any) -> dict[str, Any]:
    """Series name to column reference."""
    if isinstance(y, dict):
        return {str(name): ref for name, ref in y.items()}
    if data is not None:
        return {str(name): name for name in ([y] if _names_column(data, y) else y)}
    return {_name(data, y) or 'value': y}


def _columns(data: Any, refs: dict[str, Any], plain: bool = False) -> dict[str, list]:
    """Each reference resolved to a list: a column of *data*, or the given values. *plain* gives
    the values as ``Chart`` sends them, which is much faster for large DataFrame columns."""
    convert = to_plain if plain else list
    columns = {name: convert(_resolve(data, ref)) for name, ref in refs.items() if ref is not None}
    if len({len(c) for c in columns.values()}) > 1:
        raise ValueError(f'Columns differ in length: { {name: len(c) for name, c in columns.items()} }')
    return columns


def _resolve(data: Any, ref: Any) -> Any:
    if data is None and isinstance(ref, str):
        raise ValueError(f'{ref!r} looks like a column, but there is no data to take it from.')
    if _names_column(data, ref) and (isinstance(data, dict) or hasattr(data, 'columns')):
        columns = getattr(data, 'columns', data)
        if ref not in columns:  # asked of the pandas Index itself, whose MultiIndex finds a first level too
            names = list(columns)
            more = f' and {len(names) - _MAX_LISTED} more' if len(names) > _MAX_LISTED else ''
            raise ValueError(f'data has no column {ref!r}. It has {", ".join(map(repr, names[:_MAX_LISTED]))}{more}.')
    values = data[ref] if _names_column(data, ref) else ref
    return values if hasattr(values, 'dtype') else list(values)  # a list can be read twice, a generator can't


def _rows(columns: dict[str, list]) -> list[dict]:
    return [dict(zip(columns, row)) for row in zip(*columns.values())]
