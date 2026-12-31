"""histogram and boxplot: the shape of a column's values, binned or as quartiles."""

import bisect
from typing import Any, Literal

from ..chart import Chart
from ..js import JS, to_plain
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _colored_by, _groups, _require, _require_numbers
from ._layout import _NUMBER, _TOOLBOX, _chart, _facet, _require_table, _style
from ._stats import _even_edges, _is_number, _quantile, _unique


@_groups
def histogram(
    data: Any = None, x: Any = None, *, bins: int | list = 20, group: Any = None, normalize: bool = False,
    facet: Any = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw how one variable's values are spread out, as counts in bins.

    ```python
    histogram(df, x="score")
    ```

    Each bin counts the values from its left edge up to its right edge; the
    last bin includes both. Groups share the same bins, so their bars line
    up.

    Guide: https://dmunish.github.io/notecharts/docs/distributions

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns. A
            Series, array or list on its own is the values to draw. Without
            data, give the values themselves to the other arguments.

        x: The values to count. Their name labels the axis.
            Missing values (None, NaN) are left out.

        bins: How many bins to cut the values into, or their edges.
            - 20 (default): that many bins of equal width, from the smallest
              value to the largest.
            - [0, 10, 50, 100]: the bin edges. Values outside them are left
              out.

        group: A column that splits the values into a histogram each.
            It holds a class or a treatment, for example. The histograms
            overlap, translucent, which suits two or three groups; for more,
            use boxplot().

        normalize: Draw each bin's share of its group instead of its count.
            Groups of different sizes then compare. When the bins' widths
            differ, each share is divided by the width of its bin, so the
            bars' areas are the shares: a density, as with numpy's
            density=True.

        facet: Split the chart into small panels, a histogram per value.
            Use it when group= would pile the bars up. Every panel has the
            same bins and count axis, and they follow the order their values
            first appear in. Needs data, and works with group=. By default,
            none.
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

        ValueError: a column isn't in data, or holds text where numbers
            are drawn.

    Examples:
        >>> scores = pd.DataFrame({"score": [52, 61, 64, 68, 70,
        ...                                 71, 75, 78, 83, 91]})
        >>> histogram(scores, x="score", bins=5)

        A column, an array or a list on its own:

        >>> histogram(scores["score"], bins=5)

        Bins of your own:

        >>> histogram(scores, x="score", bins=[50, 60, 70, 80, 90, 100])

        Two groups on the same bins, as shares, so their sizes don't matter:

        >>> exams = pd.DataFrame({
        ...     "score": [52, 61, 64, 68, 70, 71, 75, 78, 83, 91, 58, 66, 73],
        ...     "class": ["A"] * 10 + ["B"] * 3,
        ... })
        >>> histogram(exams, x="score", group="class", bins=5, normalize=True)

        A histogram per class, on the same bins and axis:

        >>> histogram(exams, x="score", facet="class", bins=5)

    See Also:
        - boxplot: many groups' distributions side by side, where
          overlapping histograms would be too many.
        - bar: values per category that are already counted.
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
    _require_numbers('histogram', {table.name(x) or 'x': columns['x']}, parsed=False)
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


@_colored_by('Use x= for a box per value of a column, facet= for a panel per value')
def boxplot(
    data: Any = None, x: Any = None, y: Any = None, *, facet: Any = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw box-and-whisker plots that compare the distributions of groups.

    ```python
    boxplot(df, x="species", y="mass")
    ```

    Each box spans the middle half of the values, from the first to the
    third quartile, with a line at the median. The whiskers reach the
    furthest values within 1.5 times the box's height, and values beyond
    them are outliers. Quartiles interpolate linearly, as numpy's do.

    Guide: https://dmunish.github.io/notecharts/docs/distributions

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns. A
            Series, array or list on its own is the values to draw. Without
            data, give the values themselves to the other arguments.

        x: The groups, a box per value, in order of first appearance.
            Without it, a box per y column.

        y: The values, as a column name, a list or a dict.
            Missing values (None, NaN) are left out.
            - "mass": one column, split into the groups x names.
            - ["before", "after"]: a box per column, without x.
            - {"Before": "score_before", "After": "score_after"}: boxes with
              names of your own, without x.

        facet: Split the chart into small panels, a boxplot per value.
            Every panel shows every group, in the same order and on one
            value axis; a group with no values in a panel keeps an empty
            slot. The panels follow the order their values first appear in.
            Needs data. By default, none.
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
        >>> penguins = pd.DataFrame({
        ...     "species": ["Adelie", "Gentoo"] * 4,
        ...     "island": ["Dream"] * 4 + ["Biscoe"] * 4,
        ...     "mass": [3700, 5200, 3800, 5100, 3450, 4850, 4100, 5650],
        ... })
        >>> boxplot(penguins, x="species", y="mass")

        A box per column:

        >>> tests = pd.DataFrame({"before": [61, 70, 64, 72, 58],
        ...                       "after": [68, 75, 70, 80, 66]})
        >>> boxplot(tests, y=["before", "after"])

        A panel per island, each with a box per species, on one value axis:

        >>> boxplot(penguins, x="species", y="mass", facet="island")

    See Also:
        - histogram: one distribution in detail, with its shape.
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
        _require_numbers('boxplot', {table.name(y) or 'y': columns['y']}, parsed=False)
        groups: dict[str, list] = {g: [] for g in order or []}
        for g, v in zip(columns['group'], columns['y']):
            groups.setdefault(str(g), []).append(v)
    else:
        groups = table.columns(table.series(y))
        _require_numbers('boxplot', groups, parsed=False)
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
