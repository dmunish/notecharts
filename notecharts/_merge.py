from __future__ import annotations


def merge(base: dict, overrides: dict) -> dict:
    """Deep-merge *overrides* into a copy of *base*. A dict under ``series`` updates every
    series in a list, so one override can restyle them all."""
    merged = dict(base)
    for key, value in overrides.items():
        current = merged.get(key)
        if key == 'series' and isinstance(value, dict) and isinstance(current, list):
            merged[key] = [merge(series, value) for series in current]
        elif isinstance(value, dict) and isinstance(current, dict):
            merged[key] = merge(current, value)
        else:
            merged[key] = value
    return merged
