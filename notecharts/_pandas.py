"""The pandas plotting backend: after ``pd.options.plotting.backend = "notecharts"``, ``df.plot(...)``,
``df.hist()`` and ``df.boxplot()`` return a ``Chart`` built by the templates. pandas keywords that
have a clear meaning here are translated; any other raises ``TypeError``. The templates' own
keywords (``theme=``, ``options=``, ``palette=``, …) work too."""

from __future__ import annotations

from typing import Any

from . import templates
from ._merge import merge
from .chart import Chart
from .templates import Style

_UNSUPPORTED_KINDS = {'kde': 'histogram', 'hexbin': 'a heatmap of binned counts'}


def plot(data: Any, kind: str = 'line', x: Any = None, y: Any = None, **kwargs: Any) -> Chart:
    if kind in _UNSUPPORTED_KINDS:
        raise NotImplementedError(f'notecharts has no {kind!r} chart; try {_UNSUPPORTED_KINDS[kind]} instead.')
    kwargs = _changed(kwargs)  # accessors such as df.plot.scatter pass their own defaults (s=None, c=None)
    if hasattr(data, 'to_frame'):  # a Series plots its values over its index
        y = str(data.name) if data.name is not None else 'value'
        data = data.to_frame(y)
    if x is None and kind in ('line', 'area', 'bar', 'barh', 'pie'):
        data = data.reset_index()
        x = data.columns[0]
    data = data.rename(columns=str)  # templates take a str reference as a column name
    x = None if x is None else str(x)
    ys = [str(c) for c in data.select_dtypes('number').columns if str(c) != x] if y is None else (
        [str(y)] if isinstance(y, (str, int)) else [str(c) for c in y])

    style: dict[str, Any] = {k: kwargs.pop(k) for k in list(kwargs) if k in Style.__optional_keys__}
    extra: dict[str, Any] = {}
    if 'color' in kwargs:
        color = kwargs.pop('color')
        style['palette'] = ([color] if isinstance(color, str) else
                            [color[c] for c in ys] if isinstance(color, dict) else list(color))
    if 'legend' in kwargs:
        extra['legend'] = {'show': bool(kwargs.pop('legend'))}
    for key, axis in zip(('xlabel', 'ylabel'), ('yAxis', 'xAxis') if kind == 'barh' else ('xAxis', 'yAxis')):
        if key in kwargs:
            extra[axis] = {'name': kwargs.pop(key)}
    # Each kind takes only its own keywords, so the rest raise below rather than being ignored.
    stacked = kwargs.pop('stacked', kind == 'area') if kind in ('area', 'bar', 'barh') else False  # pandas stacks areas
    bins = kwargs.pop('bins', 10) if kind == 'hist' else None
    by = kwargs.pop('by', None) if kind in ('hist', 'box') else None
    if kwargs:
        raise TypeError(f"notecharts' pandas backend doesn't support {', '.join(kwargs)}; "
                        'set the ECharts option through options= instead.')
    if kind == 'area':
        extra['series'] = {'areaStyle': {}} | ({'stack': 'total'} if stacked else {})
    if extra:
        style['options'] = merge(extra, style.get('options') or {})

    if kind in ('line', 'area'):
        return templates.line(data, x=x, y=ys, **style)
    if kind in ('bar', 'barh'):
        return templates.bar(data, x=x, y=ys, stack=stacked, horizontal=kind == 'barh', **style)
    if kind == 'scatter':
        return templates.scatter(data, x=x, y=_one(ys, kind), **style)
    if kind == 'pie':
        return templates.pie(data, names=x, values=_one(ys, kind), **style)
    if kind == 'hist' and by is None:
        return templates.histogram(data, x=_one(ys, kind), bins=bins, **style)
    if kind == 'box' and by is not None:
        return templates.boxplot(data, x=str(by), y=_one(ys, kind), **style)
    if kind == 'box':
        return templates.boxplot(data, y=ys, **style)
    raise ValueError(f"notecharts can't draw kind={kind!r}" + (' with by=' if kind == 'hist' else ''))


def hist_series(data: Any, bins: Any = 10, **kwargs: Any) -> Chart:
    return plot(data, kind='hist', bins=bins, **_changed(kwargs, grid=True, legend=False))


def hist_frame(data: Any, column: Any = None, bins: Any = 10, **kwargs: Any) -> Chart:
    kwargs = _changed(kwargs, grid=True, legend=False, sharex=False, sharey=False)
    return plot(data, kind='hist', y=column, bins=bins, **kwargs)


def boxplot_frame(data: Any, column: Any = None, **kwargs: Any) -> Chart:
    return plot(data, kind='box', y=column, **_changed(kwargs, grid=True, rot=0))


def _changed(kwargs: dict, **defaults: Any) -> dict:
    """The keywords pandas passed with a value other than its default, which is None unless named."""
    return {k: v for k, v in kwargs.items() if v != defaults.get(k)}


def _one(ys: list, kind: str) -> str:
    if len(ys) != 1:
        raise ValueError(f'kind={kind!r} draws one column; pick it with y= (got {ys})')
    return ys[0]
