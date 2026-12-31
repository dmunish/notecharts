"""Python values to JavaScript source that is safe to place inside an HTML ``<script>``."""

import datetime
import decimal
import json
import math
import re
import sys
import uuid
from itertools import chain, repeat
from typing import Any

# Keys whose values are data, not options: no component, map or typo is looked for in them.
DATA_KEYS = ('data', 'source')
# Values already plain, by exact type: subclasses such as numpy's float64 and str_ are converted.
# A float is plain when finite, which `v - v == 0` tests inline (inf - inf and NaN aren't 0).
_PLAIN = {str, int, bool, type(None)}
# numpy's tolist() gives dates finer than Python's microseconds as integers.
_FINE_DATES = {f'datetime64[{unit}]' for unit in ('ns', 'ps', 'fs', 'as')}


class JS:
    """A JavaScript function or expression, for options that take one.

    ```python
    JS("v => '$' + v")
    ```

    Use it wherever the ECharts docs accept a function: formatter,
    valueFormatter, renderItem, symbolSize, itemStyle.color or
    animationDelay. The code goes into the options as written, and the
    echarts global is available inside it: echarts.format.addCommas(v).

    A string template often does the job without JavaScript, such as
    "{b}: {c} ({d}%)" or "{value} °C". JS runs in the notebook page and in
    exports, so use only code you trust. A chart with JS in it can't render
    where the page forbids eval (a strict Content Security Policy); one
    without can.

    Guide: https://dmunish.github.io/notecharts/docs/echarts-examples

    Args:
        js: The JavaScript source, such as "v => '$' + v.toFixed(2)".

    Examples:
        A currency axis and tooltip:

        >>> Chart({
        ...     "tooltip": {"trigger": "axis",
        ...                 "valueFormatter": JS("v => '$' + v.toLocaleString()")},
        ...     "xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed"]},
        ...     "yAxis": {"axisLabel": {"formatter": JS("v => '$' + v")}},
        ...     "series": [{"type": "bar", "data": [1200, 2000, 1500]}],
        ... })

        Each bar coloured by its value:

        >>> high = JS("p => p.value > 60 ? '#4766e5' : '#9ca3af'")
        >>> bar(x=["a", "b", "c"], y=[30, 70, 50],
        ...     options={"series": {"itemStyle": {"color": high}}})
    """

    def __init__(self, js: str) -> None:
        self.js = js

    def __repr__(self) -> str:
        return f'JS({self.js!r})'


def to_plain(obj: Any) -> Any:
    """A deep copy of *obj* made of JSON types: ``__geo_interface__`` objects as GeoJSON,
    pandas and polars DataFrames as row objects (ECharts' ``dataset.source`` format), arrays, Series
    and ranges as lists, dates as ISO strings, decimals as floats, NaN, inf and ``pd.NA`` as ``None`` (an ECharts gap), and
    pandas periods and intervals as their text. ``JS`` is kept."""
    # Plain values skip the call, which makes large row lists several times faster.
    if isinstance(obj, dict):
        return {k: v if type(v) in _PLAIN or type(v) is float and v - v == 0 else to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, range)):
        if (rows := _plain_rows(obj)) is not None:
            return rows
        return [v if type(v) in _PLAIN or type(v) is float and v - v == 0 else to_plain(v) for v in obj]
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, decimal.Decimal):
        return to_plain(float(obj)) if obj.is_finite() else None
    if isinstance(obj, (datetime.date, datetime.time)):
        return obj.isoformat() if obj == obj else None  # pandas NaT is a date that isn't equal to itself
    if hasattr(obj, '__geo_interface__'):  # GeoDataFrames, shapely geometries
        return to_plain(obj.__geo_interface__)
    if hasattr(obj, 'columns') and hasattr(obj, 'to_dict'):  # pandas and polars DataFrames
        names = list(obj.columns)  # iterating a pandas Index is slow
        if len(set(names)) < len(names):  # pandas only: rows keep the last of each name, as to_dict does
            return to_plain(obj.to_dict('records'))
        return [dict(zip(names, row)) for row in zip(*(to_plain(obj[name]) for name in names))]
    if hasattr(obj, 'to_frame') and hasattr(obj, 'index'):  # a pandas Series (an Index has no .index)
        return _plain_column(obj)
    if hasattr(obj, 'tolist'):
        if type(obj).__module__ == 'numpy' and str(obj.dtype) in _FINE_DATES:
            return _fine_dates(obj.astype('datetime64[ns]').astype(str).tolist())
        return to_plain(obj.tolist())
    if hasattr(obj, 'to_list') and hasattr(obj, 'dtype'):  # a polars Series
        return _polars_column(obj)
    if pd := sys.modules.get('pandas'):  # these can't be in the data unless pandas is imported
        if obj is pd.NA:
            return None
        if isinstance(obj, (pd.Period, pd.Interval)):
            return str(obj)
    return obj


def _plain_rows(rows: Any) -> list | None:
    """A copy of a table's *rows*, lists or dicts of plain values, or None when they are anything else. Every step
    runs in C, where a call for each of a million rows took seconds."""
    kind = {list: iter, dict: dict.values}.get(type(rows[0])) if len(rows) > 1 else None
    if kind is None or len(set(map(type, rows))) > 1:
        return None
    types = set(map(type, chain.from_iterable(map(kind, rows))))
    if not types <= _PLAIN | {float} or float in types and not all(map(math.isfinite, filter(
            float.__instancecheck__, chain.from_iterable(map(kind, rows))))):
        return None
    return [*map(type(rows[0]).copy, rows)]


def is_flat(items: Any) -> bool:
    """Whether *items* are plain values, or lists of them (a table's rows, a GeoJSON ring), checked in C."""
    return _no_nested(items) or all(map(isinstance, items, repeat(list))) and _no_nested(chain.from_iterable(items))


def is_records(items: list, without: set[str]) -> bool:
    """Whether *items* are dicts of plain values, a table's rows, that have none of the keys *without*, checked in C."""
    return all(map(isinstance, items, repeat(dict))) and without.isdisjoint(chain.from_iterable(items)) and _no_nested(
        chain.from_iterable(map(dict.values, items)))


def _no_nested(items: Any) -> bool:
    return not any(map(isinstance, items, repeat((dict, list))))


def _fine_dates(texts: Any) -> Any:
    """numpy's nanosecond texts, in lists as deep as the array, written as isoformat() writes a pandas Timestamp:
    nine digits only when the last three aren't zero, and no fraction at a whole second."""
    if isinstance(texts, list):
        return [_fine_dates(text) for text in texts]
    return None if texts == 'NaT' else texts.removesuffix('000').removesuffix('.000000')


def _plain_column(column: Any) -> list:
    """``to_plain`` of each value of a pandas Series, done by pandas where the dtype allows."""
    if column.dtype.kind in 'iub' and not column.hasnans:
        return column.tolist()
    if str(column.dtype).startswith('float'):  # numpy floats; pandas' nullable Float64 can hold NA
        return [value if math.isfinite(value) else None for value in column.tolist()]
    if column.dtype.kind == 'M' and column.dt.tz is None and (column.isna() | (column.dt.floor('s') == column)).all():
        # Whole seconds, which isoformat() writes without a fraction, as numpy does here.
        return [None if text == 'NaT' else text for text in column.to_numpy().astype('datetime64[s]').astype(str).tolist()]
    return to_plain(column.tolist())


def _polars_column(column: Any) -> list:
    """``to_plain`` of a polars Series, done by polars where the dtype allows. Polars gives nulls as None."""
    dtype = column.dtype
    if dtype.is_integer() or str(dtype) in ('Boolean', 'String'):
        return column.to_list()
    if dtype.is_float():  # a float column can hold NaN besides null
        return [None if value is None or not math.isfinite(value) else value for value in column.to_list()]
    if str(dtype).startswith('Datetime') and dtype.time_zone is None and (column.dt.nanosecond() == 0).all():
        # Whole seconds, which isoformat() writes without a fraction.
        return column.dt.to_string('%Y-%m-%dT%H:%M:%S').to_list()
    return to_plain(column.to_list())


def to_json(obj: Any) -> str:
    """Script-safe JSON."""
    return _script_safe(json.dumps(obj, separators=(',', ':')))


def to_js(obj: Any) -> str:
    """Script-safe JSON with every ``JS`` spliced in as raw JavaScript."""
    token = uuid.uuid4().hex
    snippets: list[str] = []

    def placeholder(value: Any) -> str:
        if not isinstance(value, JS):
            raise TypeError(f'{type(value).__name__} is not JSON serializable')
        snippets.append(value.js)
        return f'{token}:{len(snippets) - 1}'

    text = _script_safe(json.dumps(obj, default=placeholder, separators=(',', ':')))
    # The newline ends a // comment at a snippet's end, which would swallow the rest of the options.
    return re.sub(f'"{token}:(\\d+)"', lambda m: snippets[int(m[1])] + '\n', text)


def _script_safe(text: str) -> str:
    # In JSON, these characters only occur inside strings, where \u escapes mean the same thing.
    return text.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
