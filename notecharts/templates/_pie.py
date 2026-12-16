"""pie: one slice for each value, named by its index or a column."""

from typing import Any, Literal

from ..chart import Chart
from ..option import Option
from ..palette import PaletteName
from ._data import Table, _require
from ._layout import _TOOLBOX, _chart, _style
from ._stats import _NUMBERS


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
        the ECharts options built, to read and edit in place; to_python() writes them as code to
        go on from, for changes options= can't make.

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
    if names is not None:  # ECharts names slices by strings and numbers only, and leaves True and False blank
        columns['name'] = [str(name) for name in columns['name']]
    encode = {'value': 'value'} | ({'itemName': 'name'} if names is not None else {})
    return _chart({
        'dataset': {'source': Table.rows(columns)},
        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
        'legend': {},
        'toolbox': _TOOLBOX,
        'series': [{'type': 'pie', 'encode': encode}],
    }, len(columns['value']), style)
