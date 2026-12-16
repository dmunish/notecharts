"""scatter: points on two axes, or three for a 3D chart."""

from typing import Any, Literal

from ..chart import Chart
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _require
from ._layout import _TOOLBOX, _chart, _drawn, _facet, _require_table, _style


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
        the ECharts options built, to read and edit in place; to_python() writes them as code to
        go on from, for changes options= can't make.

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
    table = Table(data)
    if facet is not None:
        if z is not None:
            raise ValueError('facet= draws 2D panels, so it can\'t take z.')
        _require_table('scatter', table, x, facet)
        return _facet(lambda panel: _scatter_base(panel, x, y, z, group), table, facet, style,
                      _drawn(table, x, [y], False), table.name(y) or 'y')
    base = _scatter_base(table, x, y, z, group)
    return _chart(base, len(base['series']), style)


def _scatter_base(table: Table, x: Any, y: Any, z: Any, group: Any) -> dict:
    """The options of a scatter chart, before the shared keywords."""
    columns = table.columns({'x': x, 'y': y, 'z': z, 'group': group})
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
