"""Plain numbers: finite-number checks, axis bounds, bin edges and quartiles."""

import decimal
import math
import numbers
from typing import Any

_NUMBERS = (numbers.Real, decimal.Decimal)


def _nice(low: float, high: float, scale: bool) -> tuple[float, float, float]:
    """Round bounds and a tick step, about five ticks apart, that hold [low, high], and zero unless *scale*."""
    if not scale:
        low, high = min(low, 0), max(high, 0)
    if low == high:
        high = low + 1
    raw = (high - low) / 5
    unit = 10 ** math.floor(math.log10(raw))
    step = unit * next(m for m in (1, 2, 5, 10) if raw / unit <= m)

    def tidy(v: float) -> float:
        v = round(v, 10)
        return int(v) if v == int(v) else v
    return tidy(math.floor(low / step) * step), tidy(math.ceil(high / step) * step), tidy(step)


def _echarts_step(low: float, high: float, split: int) -> float:
    """The step ECharts puts between an axis' ticks, given its splitNumber."""
    raw = (high - low) / split
    unit = 10 ** math.floor(math.log10(raw))
    return unit * next((step for below, step in ((1.5, 1), (2.5, 2), (4, 3), (7, 5)) if raw / unit < below), 10)


def _unique(values) -> list:
    return list(dict.fromkeys(values))


def _is_number(v: Any) -> bool:
    return isinstance(v, _NUMBERS) and not isinstance(v, bool) and v == v


def _even_edges(values: list, n: int) -> list[float]:
    low, high = (values[0], values[-1]) if values else (0, 1)
    if low == high:
        low, high = low - 0.5, high + 0.5
    return [low + (high - low) * i / n for i in range(n + 1)]


def _quantile(sorted_values: list, q: float) -> float:
    """Linear interpolation between closest ranks, as numpy's default."""
    position = (len(sorted_values) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(sorted_values) - 1)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (position - lower)
