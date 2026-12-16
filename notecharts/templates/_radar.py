"""radar: one polygon for each series over shared axes."""

from typing import Any, Literal

from ..chart import Chart
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _require
from ._layout import _TOOLBOX, _chart, _style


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
        the ECharts options built, to read and edit in place; to_python() writes them as code to
        go on from, for changes options= can't make.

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
        table = Table(data)
        rows = Table.rows(table.columns({str(name): name for name in axes or getattr(data, 'columns', data) if name != names}))
        axes = list(rows[0]) if rows else []
        labels = table.columns({'name': names})['name'] if names is not None else [f'Series {i + 1}' for i in range(len(rows))]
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
