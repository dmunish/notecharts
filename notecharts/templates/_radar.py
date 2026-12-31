"""radar: one polygon for each series over shared axes."""

from typing import Any, Literal

from ..chart import Chart
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _colored_by, _require, _require_numbers
from ._layout import _TOOLBOX, _chart, _style


@_colored_by('Use names= for a colour per shape')
def radar(
    data: Any = None, *, axes: list | None = None, names: Any = None, values: dict | None = None,
    max: float | list | dict | None = None,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw one polygon per item over several measures, to compare profiles.

    ```python
    radar(df, names="player", max=10)
    ```

    Each row of data is a polygon, and each other column an axis. It reads
    best with up to about five items and measures on a similar scale: set
    max to put them on one.

    Guide: https://dmunish.github.io/notecharts/docs/choose-a-chart

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns.
            Without data, give the values themselves to the other arguments.

        axes: The columns to use as axes, in order.
            By default, every column except names.

        names: The column that names each polygon.
            By default, "Series 1", "Series 2", ...

        values: A dict of {polygon name: [value per axis]}, instead of data.
            Name the axes with axes.

        max: Each axis's maximum, as one number, a list or a dict.
            By default, ECharts picks each from the data.
            - 10: one maximum for every axis.
            - [10, 5, 100]: one per axis, in order.
            - {"speed": 10, "power": 5}: by axis name.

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
        >>> players = pd.DataFrame({"player": ["Ana", "Ben"], "speed": [7, 6],
        ...                         "power": [5, 8], "skill": [9, 4]})
        >>> radar(players, names="player", max=10)

        Without a DataFrame:

        >>> radar(axes=["speed", "power", "skill"],
        ...       values={"Ana": [7, 5, 9], "Ben": [6, 8, 4]}, max=10)

    See Also:
        - bar: the same values grouped by measure, which read more exactly.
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
    _require_numbers('radar', values)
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
