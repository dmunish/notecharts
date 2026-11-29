from __future__ import annotations

import datetime
import json
import math
import uuid
from typing import Any


class JSCode:
    """Wraps a raw JavaScript string to be inserted unquoted into ECharts options."""

    def __init__(self, js: str) -> None:
        self.js = js

    def __repr__(self) -> str:
        return f'JSCode({self.js!r})'


def to_plain(obj: Any) -> Any:
    """Deep-copy *obj* into JSON-ready Python: numpy/pandas values via ``tolist()``,
    dates as ISO strings, NaN/inf as ``None`` (an ECharts gap). ``JSCode`` is kept."""
    if isinstance(obj, dict):
        return {k: to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_plain(v) for v in obj]
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, (datetime.date, datetime.time)):
        return obj.isoformat()
    if hasattr(obj, 'tolist'):
        return to_plain(obj.tolist())
    return obj


def to_json(obj: Any) -> str:
    """JSON that is safe inside an HTML ``<script>`` (``<``, ``>``, ``&`` escaped)."""
    return _script_safe(json.dumps(obj))


def _script_safe(text: str) -> str:
    return text.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


class _EChartsEncoder(json.JSONEncoder):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.placeholders: dict[str, str] = {}

    def default(self, obj):
        if isinstance(obj, JSCode):
            placeholder = f'__JS_{uuid.uuid4().hex}__'
            self.placeholders[placeholder] = obj.js
            return placeholder
        return super().default(obj)


def serialize_options(options: dict) -> str:
    """Script-safe JSON with ``JSCode`` values spliced in as raw JavaScript."""
    encoder = _EChartsEncoder()
    result = _script_safe(encoder.encode(options))
    for placeholder, js_code in encoder.placeholders.items():
        result = result.replace(f'"{placeholder}"', js_code)
    return result


def contains_jscode(value: Any) -> bool:
    if isinstance(value, JSCode):
        return True
    if isinstance(value, dict):
        return any(contains_jscode(v) for v in value.values())
    if isinstance(value, list):
        return any(contains_jscode(v) for v in value)
    return False
