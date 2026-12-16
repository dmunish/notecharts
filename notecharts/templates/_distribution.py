"""histogram and boxplot: the shape of a column's values, binned or as quartiles."""

import bisect
from typing import Any, Literal

from ..chart import Chart
from ..js import JS, to_plain
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _require
from ._layout import _NUMBER, _TOOLBOX, _chart, _facet, _require_table, _style
from ._stats import _even_edges, _is_number, _quantile, _unique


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
        the ECharts options built, to read and edit in place; to_python() writes them as code to
        go on from, for changes options= can't make.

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
    table, x = Table.of(data, x)
    _require('histogram', x=x)
    if facet is not None:
        _require_table('histogram', table, x, facet)
        values = sorted(v for v in to_plain(table.resolve(x)) if _is_number(v))
        edges = list(bins) if not isinstance(bins, int) else _even_edges(values, bins)
        heights = lambda panels: {'yAxis': [[0, max((r[2] for p in panels for s in p['series'] for r in s['data']), default=1)]]}
        return _facet(lambda panel: _histogram_base(panel, x, group, edges, normalize), table, facet, style, heights,
                      table.name(x) or 'count')
    base = _histogram_base(table, x, group, bins, normalize)
    return _chart(base, len(base['series']), style)


def _histogram_base(table: Table, x: Any, group: Any, bins: int | list, normalize: bool) -> dict:
    names = None if group is None else [str(g) for g in table.resolve(group)]
    columns = table.columns({'x': x} | ({'group': names} if names else {}), plain=True)
    groups: dict[Any, list] = {}
    for i, v in enumerate(columns['x']):
        if _is_number(v):
            groups.setdefault(names[i] if names else None, []).append(v)
    values = sorted(v for vs in groups.values() for v in vs)
    edges = list(bins) if not isinstance(bins, int) else _even_edges(values, bins)
    widths = [hi - lo for lo, hi in zip(edges, edges[1:])]
    density = normalize and max(widths) - min(widths) > 1e-9 * (edges[-1] - edges[0])
    name = table.name(x)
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
        the ECharts options built, to read and edit in place; to_python() writes them as code to
        go on from, for changes options= can't make.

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
    table, y = Table.of(data, y)
    _require('boxplot', y=y)
    if facet is not None:
        _require_table('boxplot', table, x, facet, need_x=False)
        order = _unique(str(g) for g in to_plain(table.resolve(x))) if x is not None else None
        refs = [y] if x is not None else list(table.series(y).values())
        drawn = {'yAxis': [to_plain(table.resolve(ref)) for ref in refs]}
        return _facet(lambda panel: _boxplot_base(panel, x, y, order), table, facet, style, drawn, legend=False, colors=1)
    return _chart(_boxplot_base(table, x, y, None), 1, style)


def _boxplot_base(table: Table, x: Any, y: Any, order: list[str] | None) -> dict:
    if x is not None:
        columns = table.columns({'group': x, 'y': y})
        groups: dict[str, list] = {g: [] for g in order or []}
        for g, v in zip(columns['group'], columns['y']):
            groups.setdefault(str(g), []).append(v)
    else:
        groups = table.columns(table.series(y))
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
