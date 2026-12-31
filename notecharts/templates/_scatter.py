"""scatter: points on two axes, or three for a 3D chart."""

import math
from typing import Any, Literal

from ..chart import Chart
from ..js import JS
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _groups, _require, _require_numbers
from ._layout import _MANY, _TOOLBOX, _chart, _drawn, _facet, _require_table, _style


@_groups
def scatter(
    data: Any = None, x: Any = None, y: Any = None, *, group: Any = None, facet: Any = None, z: Any = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw points that show how two variables relate, or three in 3D.

    ```python
    scatter(df, x="bill", y="mass")
    ```

    The axes fit the data instead of starting at zero, and are named after
    their columns. With z, the points are drawn in 3D by ECharts-GL, which
    loads by itself (640 KB): drag to rotate, scroll to zoom.

    Past 5,000 points in 2D, the dots get small, see-through and without an
    outline, so dense places look darker. Hovering still reads a point. The
    "svg" renderer, and SVG and PDF files, can't show density and draw a
    pale, even cloud, so save a PNG. Options that style each point, a
    visualMap or a JS function, keep the full dots, which are slow past
    20,000 points.

    Guide: https://dmunish.github.io/notecharts/docs/scatter-plots

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns.
            Without data, give the values themselves to the other arguments.

        x: The horizontal positions.

        y: The vertical positions.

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

        z: The depth positions, which draw the points in 3D.
            They can't be used with facet=.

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
        ...     "species": ["Adelie"] * 2 + ["Gentoo"] * 2 + ["Chinstrap"] * 2,
        ...     "bill": [39.1, 40.3, 47.5, 49.1, 49.5, 50.2],
        ...     "mass": [3750, 3800, 5200, 5100, 3650, 3800],
        ... })
        >>> scatter(penguins, x="bill", y="mass")

        A colour per species:

        >>> scatter(penguins, x="bill", y="mass", group="species")

        A panel per species, on the same axes:

        >>> scatter(penguins, x="bill", y="mass", facet="species")

        In 3D:

        >>> scatter(x=[1, 2, 3, 4], y=[2, 1, 4, 3], z=[3, 4, 1, 2])

    See Also:
        - line: y that changes along an ordered x, such as time.
        - heatmap: a correlation matrix, to see many pairs of variables at
          once.
        - Chart: ECharts options written by hand, for charts no template
          draws.
    """
    style = _style(locals())
    _require('scatter', x=x, y=y)
    table = Table(data)
    if facet is not None:
        if z is not None:
            raise ValueError('facet= draws 2D panels, so it can\'t take z.')
        _require_table('scatter', table, x, facet)
        rows = len(table.resolve(x))
        return _zoomable(_facet(lambda panel: _scatter_base(panel, x, y, z, group, style, rows), table, facet, style,
                                _drawn(table, x, [y], False), table.name(y) or 'y'))
    base = _scatter_base(table, x, y, z, group, style)
    return _zoomable(_chart(base, len(base['series']), style))


def _scatter_base(table: Table, x: Any, y: Any, z: Any, group: Any, style: dict[str, Any], rows: int | None = None) -> dict:
    """The options of a scatter chart of *rows* points, which facet= splits over panels, before the shared keywords."""
    columns = table.columns({'x': x, 'y': y, 'z': z, 'group': group})
    groups = columns.pop('group', None)
    for key, ref in {'x': x, 'y': y, 'z': z}.items():
        if key in columns:
            _require_numbers('scatter', {table.name(ref) or key: columns[key]}, f'{key}Axis' + '3D' * (z is not None), style['options'])
    points: dict[str | None, list] = {}
    for i, point in enumerate(zip(*columns.values())):
        points.setdefault(str(groups[i]) if groups else None, []).append(list(point))
    kind = 'scatter' if z is None else 'scatter3D'
    series = [{'type': kind, 'data': p} | ({'name': name} if name is not None else {}) for name, p in points.items()]
    names = {key: {'name': name} if (name := table.name(ref)) else {} for key, ref in {'x': x, 'y': y, 'z': z}.items()}
    if z is None and (rows := rows or len(columns['x'])) > _MANY and not _styled_by_point(style['options'] or {}):
        series, key = [one | _cloud(rows) for one in series], {'itemStyle': {'opacity': 1}}
    else:
        key = {}
    if z is None:  # the axis names take their room from the plot
        base = {'grid': {'outerBoundsContain': 'all'},
                **{f'{key}Axis': {'scale': True, **names[key], 'nameLocation': 'middle'} for key in 'xy'}}
    else:
        base = {'grid3D': {}, **{f'{key}Axis3D': names[key] for key in 'xyz'}}
    return {**base, 'tooltip': {}, 'legend': {'show': len(series) > 1, **key}, 'toolbox': _TOOLBOX, 'series': series}


def _cloud(rows: int) -> dict[str, Any]:
    """The series options that draw *rows* points as a cloud, darker where they are dense: ECharts' large mode, which
    lays see-through dots over each other only under 4 px. Outlines would cover the dots beneath them."""
    return {'large': True, 'largeThreshold': 0, 'symbolSize': 3,  # 0: small groups get the same dots
            'itemStyle': {'opacity': round(max(0.15, 0.4 * math.sqrt(_MANY / rows)), 2), 'borderWidth': 0}}


def _zoomable(chart: Chart) -> Chart:
    """The same chart, whose zooms keep the points out of view: ECharts' large mode throws on a series that a zoom
    has emptied, and the chart goes blank."""
    series, zooms = chart.options['series'], chart.options.get('dataZoom') or []
    if isinstance(series, list) and any(one.get('large') for one in series):
        feature = (chart.options.get('toolbox') or {}).get('feature') or {}
        for zoom in [*(zooms if isinstance(zooms, list) else [zooms]), feature.get('dataZoom')]:
            if isinstance(zoom, dict):
                zoom.setdefault('filterMode', 'none')
    return chart


def _styled_by_point(options: dict[str, Any]) -> bool:
    """Whether a user's *options* style each point by its value, which large mode ignores."""
    series = options.get('series')
    series = series if isinstance(series, dict) else {}
    return 'visualMap' in options or any(isinstance(value, JS) for value in (
        series.get('symbol'), series.get('symbolSize'), (series.get('itemStyle') or {}).get('color')))
