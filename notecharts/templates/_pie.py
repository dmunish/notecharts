"""pie: one slice for each value, named by its index or a column."""

from typing import Any, Literal

from ..chart import Chart
from ..option import Option
from ..palette import PaletteName
from ..themes import look_of
from ._data import Table, _colored_by, _require, _require_numbers, _warn
from ._layout import _TOOLBOX, _chart, _style
from ._stats import _NUMBERS


_MAX_SLICES = 10  # the colours of the light and dark looks


@_colored_by('Use names= for a colour per slice')
def pie(
    data: Any = None, names: Any = None, values: Any = None, *,
    title: str | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    palette: PaletteName | str | list[str] | None = None,
    width: str | int | None = None, height: str | int | None = None,
    options: Option | dict[str, Any] | None = None,
) -> Chart:
    """Draw slices that show the parts of a whole.

    ```python
    pie(df, names="answer", values="count")
    ```

    Each slice's label says its name and share, so there is no legend. On a
    narrow chart the labels wrap and the pie makes room for them. Change their
    text with options={"series": {"label": {"formatter": "{b}: {c}"}}}, where
    {b} is the name, {c} the size and {d} the percentage. options={"legend":
    {}} adds a legend.

    With more than 10 slices, colours repeat and names crowd, so pie() warns
    and shows how to group the small ones into "Other". It never groups them
    itself.

    Guide: https://dmunish.github.io/notecharts/docs/pie-charts

    Args:
        data: The table to draw, as a DataFrame or a dict of columns.
            pandas and polars DataFrames both work, and a dict's columns must
            be equal in length. The other data arguments name the columns. A
            Series, array or list on its own is the values to draw. Without
            data, give the values themselves to the other arguments.

        names: The slice labels. By default, the pandas index.
            value_counts() makes such an index, with its counts as the
            values.

        values: The slice sizes, or a dict of {label: size}.
            The dict can also be given as data.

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
        >>> pie({"Yes": 62, "No": 30, "Unsure": 8})

        How often each value occurs in a column:

        >>> pie(pd.Series(["Yes", "No", "Yes"]).value_counts())

        From a DataFrame:

        >>> answers = pd.DataFrame({"answer": ["Yes", "No", "Unsure"],
        ...                         "count": [62, 30, 8]})
        >>> pie(answers, names="answer", values="count",
        ...     title="Would you recommend us?")

    See Also:
        - bar: the sizes side by side. It reads more accurately with more
          than about six parts, or with parts of similar size.
    """
    style = _style(locals())
    if values is None and isinstance(data, dict) and all(isinstance(v, _NUMBERS) for v in data.values()):
        table, values = Table(), data
    else:
        table, values = Table.of(data, values)
    if isinstance(values, dict):
        names, values = list(values), list(values.values())
    _require('pie', values=values)
    values = table.resolve(values)
    if names is None:
        names = Table.index([values])
    columns = table.columns({'name': names, 'value': values})
    _require_numbers('pie', {table.name(values) or 'values': columns['value']})
    if names is not None:  # ECharts names slices by strings and numbers only, and leaves True and False blank
        columns['name'] = [str(name) for name in columns['name']]
    chart = _chart({
        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
        'toolbox': _TOOLBOX,
        # Not a dataset, whose whole row would be the tooltip's {c}
        'series': [{
            'type': 'pie', 'data': Table.rows(columns), 'percentPrecision': 1,
            'label': {'formatter': '{b} {d}%', 'overflow': 'break'},
            'labelLine': {'length': 10, 'length2': 10},
        }],
    }, len(columns['value']), style)
    colors = chart.options.get('color') or look_of(chart.theme).colors
    own = len({str(color) for color in colors}) if isinstance(colors, (list, tuple)) else 1
    if (count := len(columns['value'])) > _MAX_SLICES and own < count:
        _warn(f'pie() has {count} slices, and its colours repeat past {own}. Group the small ones into "Other":\n'
              f'    top = sizes.nlargest({_MAX_SLICES - 1})  # sizes: a Series, a size per name\n'
              '    top["Other"] = sizes.sum() - top.sum()\n'
              '    pie(top)\n'
              'Or give each slice its own colour with palette=.', UserWarning)
    return chart
