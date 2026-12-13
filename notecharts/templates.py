"""Charts made from a DataFrame in one call: bar, line, scatter, histogram, boxplot, heatmap, pie
and radar. Each builds ordinary ECharts options, which chart.options shows, to read and adapt."""

import bisect
import datetime
import decimal
import numbers
from typing import Any, Literal

from ._merge import merge
from .chart import Chart
from .js import JS, to_plain
from .option import Option
from .palette import PaletteName
from .palette import palette as sample
from .themes import THEMES, ThemeName

_TOOLBOX = {'feature': {'restore': {}, 'saveAsImage': {}}}
# A diverging scale's ends; its middle is the theme's surface, so values near zero recede on any look.
_DIVERGING = sample('RdBu', 2, reverse=True)
_MAX_LABELLED_CELLS = 200
_NUMBERS = (numbers.Real, decimal.Decimal)
_MAX_LISTED = 20  # column names in an error
STYLE_KEYWORDS = ('title', 'palette', 'font', 'options', 'theme', 'width', 'height', 'renderer', 'pixel_ratio')

# Rounds to 2 decimals; adding 0 turns the -0 that rounding leaves on tiny negatives into 0.
_NUMBER = JS("function (v) { return v == null ? '' : (Math.round(v * 100) / 100 + 0).toLocaleString(); }")


def bar(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, stack: bool = False,
    horizontal: bool = False,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
) -> Chart:
    """Draw bars that compare a value across categories.

    Use it for a total or a count per category. For change over time, use line(); for how one
    variable is distributed, histogram(). Several series stand side by side, or stack. The
    toolbox switches between bars, lines and stacks, and the mouse wheel zooms.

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
        stack: Pile the series on top of each other, so each bar's height is the category's
            total.
        horizontal: Lay the bars sideways, first category at the top, which leaves room for
            long labels.
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

    Returns:
        The chart, which shows itself as a cell's last expression. Its options attribute holds
        the ECharts options built: copy and edit them into a Chart for changes options= can't
        make.

    Raises:
        TypeError: a needed argument is missing; the message names it.
        ValueError: a column isn't in data, the columns differ in length, or a series would
            have two bars at one category; the message shows how to aggregate them.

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

    See Also:
        line: the same data as lines, for change over time.
        histogram: bars of how one variable is distributed, binned for you.
        Chart: the ECharts options written by hand.
    """
    return _cartesian('bar', data, x, y, group, _style(locals()), stack=stack, horizontal=horizontal)


def line(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
) -> Chart:
    """Draw lines that show how values change: over time, over training epochs, or along x.

    The x axis follows the data: numbers get a numeric axis that starts at the data, dates a
    time axis, and anything else categories in the order given, pandas periods included: call
    to_timestamp() on them for a time axis. On numeric and time axes the lines drop their dots
    and vertical gridlines, which would crowd dense data; only a point with no neighbour to draw
    a line to keeps its dot. Hovering shows every series' value at that x. The toolbox switches
    between lines, bars and stacks, and the mouse wheel zooms.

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
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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

    See Also:
        bar: the same data as bars, to compare categories.
        scatter: points, for two variables without an order.
        Chart: the ECharts options written by hand.
    """
    return _cartesian('line', data, x, y, group, _style(locals()))


def scatter(
    data: Any = None, x: Any = None, y: Any = None, z: Any = None, *, group: Any = None,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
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
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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

    See Also:
        line: for y that changes along an ordered x.
        Chart: the ECharts options written by hand.
    """
    style = _style(locals())
    _require('scatter', x=x, y=y)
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


def histogram(
    data: Any = None, x: Any = None, *, bins: int | list = 20,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
) -> Chart:
    """Draw how one variable's values are distributed, as counts in bins.

    Each bin holds the values from its left edge up to its right edge, the last bin both edges
    included. Hovering a bar shows its range and count. To compare the distributions of
    several groups, use boxplot().

    Args:
        data: A pandas or polars DataFrame, or a dict of equal-length columns, whose columns
            the other data arguments name. Or the values to draw on their own: a Series such as
            df["sales"], an array or a list. Without data, the other arguments are the values
            themselves: lists, arrays or Series.
        x: The values to count, whose name labels the axis. Missing values (None, NaN) are left
            out.
        bins: The number of equal-width bins between the smallest and largest value, or the
            bin edges: [0, 10, 50, 100]. Values outside the edges are left out.
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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

    See Also:
        boxplot: the distributions of several groups side by side.
        bar: values per category, already counted.
    """
    style = _style(locals())
    data, x = _values(data, x)
    _require('histogram', x=x)
    values = sorted(v for v in _columns(data, {'x': x}, plain=True)['x'] if _is_number(v))
    edges = list(bins) if not isinstance(bins, int) else _even_edges(values, bins)
    counts = [0] * (len(edges) - 1)
    for v in values:
        if edges[0] <= v <= edges[-1]:
            counts[min(bisect.bisect_right(edges, v) - 1, len(counts) - 1)] += 1
    name = _name(data, x)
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


def boxplot(
    data: Any = None, x: Any = None, y: Any = None, *,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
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
        title: Text above the chart. Without one, the chart moves up into its space.
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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

    See Also:
        histogram: one distribution in detail.
    """
    style = _style(locals())
    data, y = _values(data, y)
    _require('boxplot', y=y)
    if x is not None:
        columns = _columns(data, {'group': x, 'y': y})
        groups: dict[str, list] = {}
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


def heatmap(
    data: Any = None, x: Any = None, y: Any = None, value: Any = None, *,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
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
        palette: The colour scale, low to high: a palette name, a list of colours, or
            palette() keywords as a dict, {"palette": "Viridis", "reverse": True}. By default,
            the theme's scale; values on both sides of zero get a diverging scale centred on
            zero, where it fades into the background. Names are case-insensitive; editors
            complete all 185, and browse_palettes() shows them. Good ones:
            sequential, for low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            diverging, for both sides of a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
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
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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
    data: Any = None, axes: list | None = None, names: Any = None, values: dict | None = None,
    max: float | list | dict | None = None, *,
    title: str | None = None, palette: PaletteName | str | list[str] | dict | None = None,
    font: str | None = None, options: Option | dict[str, Any] | None = None,
    theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                   'studio', 'light', 'dark'] | dict = 'notecharts',
    width: str | int = 700, height: str | int = 500, renderer: Literal['canvas', 'svg'] = 'canvas',
    pixel_ratio: float | None = None,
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
        palette: The series colours: a palette name, a list of colours, or palette()
            keywords as a dict, {"palette": "Viridis", "reverse": True}. By default, the
            theme's colours. Names are case-insensitive; editors complete all 185, and
            browse_palettes() shows them. Good ones, by what the colour shows:
            categories: "Tableau", "Set2", "Dark2", "Bold", "Safe" (colour-blind safe).
            order, low to high: "Viridis", "Magma", "Teal", "Blues", "YlOrRd".
            distance from a midpoint: "RdBu", "PuOr", "BrBG".
        font: A font family for all text, such as "Inter", loaded from Google Fonts. By
            default, the theme's. Quote a name that contains a digit: "'Source Serif 4'".
        options: ECharts options merged over the ones built, for anything the keywords don't
            cover: {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values
            replace; a "series" dict applies to every series.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        width: The chart's width: a number of pixels, or a CSS size such as "100%". Default
            700, which suits a notebook. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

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
               stack: bool = False, horizontal: bool = False) -> Chart:
    def flip(a, b):  # horizontal charts put categories on the y axis
        return (b, a) if horizontal else (a, b)

    data, y = _values(data, y)
    _require(kind, y=y)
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
    if (font := style.pop('font')) is not None:
        base['textStyle'] = {'fontFamily': font}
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
