"""Python values to JavaScript source that is safe to place inside an HTML ``<script>``."""

from __future__ import annotations

import datetime
import json
import math
import re
import uuid
from typing import Any


class JSCode:
    """Raw JavaScript (e.g. a formatter function) placed unquoted into the chart options."""

    def __init__(self, js: str) -> None:
        self.js = js

    def __repr__(self) -> str:
        return f'JSCode({self.js!r})'


def to_plain(obj: Any) -> Any:
    """A deep copy of *obj* made of JSON types: ``__geo_interface__`` objects as GeoJSON,
    DataFrames as row objects (ECharts' ``dataset.source`` format), numpy/pandas values via
    ``tolist()``, dates as ISO strings, NaN/inf as ``None`` (an ECharts gap). ``JSCode`` is kept."""
    if isinstance(obj, dict):
        return {k: to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_plain(v) for v in obj]
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, (datetime.date, datetime.time)):
        return obj.isoformat() if obj == obj else None  # pandas NaT is a date that isn't equal to itself
    if hasattr(obj, '__geo_interface__'):  # GeoDataFrames, shapely geometries
        return to_plain(obj.__geo_interface__)
    if hasattr(obj, 'columns') and hasattr(obj, 'to_dict'):
        return to_plain(obj.to_dict('records'))
    if hasattr(obj, 'tolist'):
        return to_plain(obj.tolist())
    return obj


def to_json(obj: Any) -> str:
    """Script-safe JSON."""
    return _script_safe(json.dumps(obj))


def to_js(obj: Any) -> str:
    """Script-safe JSON with every ``JSCode`` spliced in as raw JavaScript."""
    token = uuid.uuid4().hex
    snippets: list[str] = []

    def placeholder(value: Any) -> str:
        if not isinstance(value, JSCode):
            raise TypeError(f'{type(value).__name__} is not JSON serializable')
        snippets.append(value.js)
        return f'{token}:{len(snippets) - 1}'

    text = _script_safe(json.dumps(obj, default=placeholder))
    return re.sub(f'"{token}:(\\d+)"', lambda m: snippets[int(m[1])], text)


def _script_safe(text: str) -> str:
    # In JSON, these characters only occur inside strings, where \u escapes mean the same thing.
    return text.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
