"""A template's data, and what its references mean.

A reference is a column's name when there is data (any single value is one, as ``df.pivot`` and headerless
files give integer columns; a tuple isn't, since ``y=("a", "b")`` means two columns), else the values
themselves. Series and row keys are the names as strings."""

import datetime
import functools
import os
from typing import Any, Callable, TypeVar

from .._typos import _warn
from ..js import to_plain

_MAX_LISTED = 20  # column names in an error
_Template = TypeVar('_Template', bound=Callable)


def _colored_by(instead: str) -> Callable[[_Template], _Template]:
    """Answer color= and hue=, other libraries' names for what colours the marks, which Python alone calls
    unexpected: *instead* says what does it here. The template keeps its own signature for editors and help()."""
    def answer(template: _Template) -> _Template:
        @functools.wraps(template)
        def call(*args: Any, **kwargs: Any) -> Any:
            if other := next((name for name in ('color', 'hue') if name in kwargs), None):
                raise TypeError(f'{template.__name__}() has no {other}=. {instead}, and palette= to choose the colours.')
            return template(*args, **kwargs)
        return call
    return answer


_groups = _colored_by('Use group= for a series per value of a column')


def _require(template: str, **arguments: Any) -> None:
    """Raise when an argument the template can't do without is left out."""
    if missing := [name for name, value in arguments.items() if value is None]:
        raise TypeError(f'{template}() needs {" and ".join(missing)}: the name of a column in data, or the values themselves.')


def _require_numbers(template: str, columns: dict[Any, Any], axis: str | None = None, options: Any = None,
                     parsed: bool = True) -> None:
    """Raise when one of *columns*, values by name, has text or dates where numbers are drawn: ECharts would
    draw nothing there, without a word. *axis* is the one they lie along, which takes anything once *options*
    give it a type. ECharts reads numbers written as text and '-', its own gap; a template that computes with
    the values itself (*parsed* is False) doesn't."""
    own = (options or {}).get(axis) or {}
    if isinstance(own, dict) and own.get('type', 'value') not in ('value', 'log'):
        return
    for name, values in columns.items():
        if set(map(type, values)) <= {int, float, bool, type(None)}:
            continue
        for value, plain in zip(values, to_plain(values)):
            if not isinstance(plain, str) or parsed and (plain.strip() in ('', '-') or _reads_as_number(plain)):
                continue
            kind = 'text' if isinstance(value, str) else 'dates' if isinstance(value, datetime.date) else type(value).__name__
            raise ValueError(
                f'{template}() draws numbers, but {name!r} holds {kind}, such as {plain!r}. '
                + ('Choose a column of numbers, or convert this one with pd.to_numeric()' if kind == 'text' else 'Give it numbers')
                + (f', or give the axis its type: options={{"{axis}": {{"type": "{"time" if kind == "dates" else "category"}"}}}}.'
                   if axis is not None else '.'))


def _reads_as_number(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True


def _warn_empty() -> None:
    _warn('The data has no rows, so the chart is empty.', UserWarning)


class Table:
    """The data a template draws from, a DataFrame or a dict of columns, or none. It resolves references
    to plain columns and names the series."""

    def __init__(self, data: Any = None) -> None:
        if isinstance(data, (str, os.PathLike)):
            raise TypeError(f'data is {os.fspath(data)!r}, not a table. Read a file into a DataFrame first, '
                            'such as pd.read_csv("sales.csv").')
        self.data = data

    @classmethod
    def of(cls, data: Any, values: Any) -> tuple['Table', Any]:
        """The table and the values a template draws from it. A Series, array or list given as *data* is those
        values itself, recognised by its type: it has one dimension, where a table has two."""
        if values is None and (isinstance(data, (list, tuple, range)) or len(getattr(data, 'shape', ())) == 1):
            return cls(), data
        return cls(data), values

    def is_column(self, ref: Any) -> bool:
        """Whether a reference is a column's name, as any single value is when there is data: "sales", 0, 2024."""
        return self.data is not None and (isinstance(ref, str) or not hasattr(ref, '__iter__'))

    def name(self, ref: Any) -> str | None:
        """What a reference is called: its column's name, or its own when it is a Series that has one."""
        name = ref if self.is_column(ref) else getattr(ref, 'name', None)
        return None if name is None or name == '' else str(name)

    def series(self, y: Any) -> dict[str, Any]:
        """Series name to column reference."""
        if isinstance(y, dict):
            return {str(name): ref for name, ref in y.items()}
        if self.data is not None:
            return {str(name): name for name in ([y] if self.is_column(y) else y)}
        return {self.name(y) or 'value': y}

    def resolve(self, ref: Any) -> Any:
        """The values a reference stands for: a column of the data, or the given values."""
        data = self.data
        if data is None and isinstance(ref, str):
            raise ValueError(f'{ref!r} looks like a column, but there is no data to take it from.')
        if self.is_column(ref) and (isinstance(data, dict) or hasattr(data, 'columns')):
            columns = getattr(data, 'columns', data)
            if ref not in columns:  # asked of the pandas Index itself, whose MultiIndex finds a first level too
                names = list(columns)
                more = f' and {len(names) - _MAX_LISTED} more' if len(names) > _MAX_LISTED else ''
                raise ValueError(f'data has no column {ref!r}. It has {", ".join(map(repr, names[:_MAX_LISTED]))}{more}.')
        values = data[ref] if self.is_column(ref) else ref
        return values if hasattr(values, 'dtype') else list(values)  # a list can be read twice, a generator can't

    def columns(self, refs: dict[str, Any], plain: bool = False) -> dict[str, list]:
        """Each reference resolved to a list: a column of the data, or the given values. *plain* gives
        the values as ``Chart`` sends them, which is much faster for large DataFrame columns."""
        convert = to_plain if plain else list
        columns = {name: convert(self.resolve(ref)) for name, ref in refs.items() if ref is not None}
        if len({len(c) for c in columns.values()}) > 1:
            raise ValueError(f'Columns differ in length: { {name: len(c) for name, c in columns.items()} }')
        if columns and not any(columns.values()):
            _warn_empty()
        return columns

    def take(self, rows: list[int]) -> 'Table':
        """The rows at positions *rows* of a DataFrame or a dict of columns."""
        data = self.data
        if hasattr(data, 'iloc'):
            return Table(data.iloc[rows])
        if hasattr(data, 'columns'):  # polars
            return Table(data[rows])
        return Table({name: [list(column)[i] for i in rows] for name, column in data.items()})

    @staticmethod
    def index(columns: list) -> Any:
        """The pandas index that *columns* share, as a Series named as reset_index() would, or None when
        none of them has one."""
        indexes = [column.index for column in columns if hasattr(column, 'iloc')]  # a DataFrame or a Series
        if any(not index.equals(indexes[0]) for index in indexes):
            raise ValueError('The Series have different indexes, so their values have no x in common: pass x=.')
        if not indexes:
            return None
        return indexes[0].to_series(name='index' if indexes[0].name is None else indexes[0].name)

    @staticmethod
    def rows(columns: dict[str, list]) -> list[dict]:
        return [dict(zip(columns, row)) for row in zip(*columns.values())]
