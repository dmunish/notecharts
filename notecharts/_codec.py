"""Compact payload encoding; ``decode`` in chart.js is the inverse.

Payload: Z85(deflate([kind][u32 length][text][tables])). The text is the tree with each large,
column-typed ``data``/``source`` array replaced by an ``@@C<i>@@`` marker; ``tables`` is a
uvarint count followed by those arrays, column by column. The text is JSON, or JavaScript when
the tree holds ``JS`` values (kind ``_JAVASCRIPT``), which is the only case that needs ``eval``.

A column is: kind byte, the positions of its nulls, then its other values. Numbers are
delta-coded integers at the smallest exact decimal scale (else float64), strings are
dictionary-coded, and ISO timestamps (as ``to_plain`` writes them) are delta-coded counts of
days, seconds or microseconds, re-formatted to the identical text in the browser.
"""

from __future__ import annotations

import datetime
import math
import re
import struct
import zlib
from typing import Any

from .js import to_js, to_json

_Z85 = b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#'

# Text kinds, table shapes, column kinds and timestamp units, mirrored in chart.js.
_JSON, _JAVASCRIPT = 0, 1
_FLAT, _ROWS, _OBJECTS = 0, 1, 2
_SCALED, _FLOAT64, _STRING, _TIME = 0, 1, 2, 3
_DAYS, _SECONDS, _MICROSECONDS = 0, 1, 2

# Raw deflate, which browsers decompress natively. At level 4 payloads come within 5% of zstd's size
# and take as long to compress; higher levels are much slower on large payloads.
_DEFLATE_LEVEL = 4
_MIN_ROWS = 4
_MAX_DECIMALS = 6
_SAFE_INT = 2 ** 51  # deltas < 2**52, so zigzagged values stay JS-safe (< 2**53)
_EPOCH = datetime.datetime(1970, 1, 1)
_ISO = re.compile(r'\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(\.\d{6})?)?([+-]\d{2}:\d{2})?')


def compress(tree: Any) -> str:
    """*tree* as a JS string literal holding the compressed payload."""
    tables: list[bytes] = []
    tree = _extract_tables(tree, tables)
    try:
        kind, text = _JSON, to_json(tree)
    except TypeError:  # a JS value
        kind, text = _JAVASCRIPT, to_js(tree)
    encoded = text.encode('utf-8')
    packed = bytearray(struct.pack('<BI', kind, len(encoded)) + encoded)
    _write_uvarint(packed, len(tables))
    for table in tables:
        packed += table
    deflate = zlib.compressobj(_DEFLATE_LEVEL, zlib.DEFLATED, -15)
    return to_json(_z85(deflate.compress(packed) + deflate.flush()))


def _extract_tables(node: Any, tables: list[bytes]) -> Any:
    """A copy of *node* with column-typed arrays moved into *tables*."""
    if isinstance(node, list):
        return [_extract_tables(item, tables) for item in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        table = _encode_table(value) if key in ('data', 'source') else None
        if table is None:
            out[key] = _extract_tables(value, tables)
        else:
            out[key] = f'@@C{len(tables)}@@'
            tables.append(table)
    return out


def _encode_table(data: Any) -> bytes | None:
    """Columnar bytes for *data*, or None unless every column holds only numbers or only
    strings (plus nulls)."""
    if not isinstance(data, list) or len(data) < _MIN_ROWS:
        return None
    first, keys = data[0], []
    if isinstance(first, list):
        if not all(isinstance(row, list) and len(row) == len(first) for row in data):
            return None
        shape, columns = _ROWS, [list(column) for column in zip(*data)]
    elif isinstance(first, dict):
        keys = list(first)
        if not all(isinstance(k, str) for k in keys) or not all(
            isinstance(row, dict) and row.keys() == first.keys() for row in data
        ):
            return None
        shape, columns = _OBJECTS, [[row[k] for row in data] for k in keys]
    else:
        shape, columns = _FLAT, [data]
    if not columns:
        return None

    buf = bytearray([shape])
    _write_uvarint(buf, len(columns))
    for key in keys:
        _write_string(buf, key)
    _write_uvarint(buf, len(data))
    for column in columns:
        if not _write_column(buf, column):
            return None
    return bytes(buf)


def _write_column(buf: bytearray, column: list) -> bool:
    values = [v for v in column if v is not None]
    encoded = _encode_values(values)
    if encoded is None:
        return False
    kind, body = encoded
    buf.append(kind)
    _write_deltas(buf, [i for i, v in enumerate(column) if v is None])
    buf += body
    return True


def _encode_values(values: list) -> tuple[int, bytearray] | None:
    """(kind, bytes) for a column's non-null values, or None if they mix types."""
    body = bytearray()
    if values and all(isinstance(v, str) for v in values):
        if times := _as_times(values):
            unit, suffix, counts = times
            body.append(unit)
            _write_string(body, suffix)
            _write_deltas(body, counts)
            return _TIME, body
        index = {s: i for i, s in enumerate(dict.fromkeys(values))}
        _write_uvarint(body, len(index))
        for s in index:
            _write_string(body, s)
        for v in values:
            _write_uvarint(body, index[v])
        return _STRING, body
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in values):
        return None
    # The smallest decimal scale that reproduces every value exactly, else raw float64.
    for decimals in range(_MAX_DECIMALS + 1):
        scale = 10 ** decimals
        ints = [round(v * scale) for v in values]
        if all(abs(i) < _SAFE_INT and i / scale == v for i, v in zip(ints, values)):
            body.append(decimals)
            _write_deltas(body, ints)
            return _SCALED, body
    return _FLOAT64, bytearray(struct.pack(f'<{len(values)}d', *values))


def _as_times(values: list[str]) -> tuple[int, str, list[int]] | None:
    """(unit, timezone suffix, counts since 1970) if every value is an ISO timestamp of one
    shape that formats back to exactly the same text, else None."""
    first = _ISO.fullmatch(values[0])
    if not first:
        return None
    suffix = first[3] or ''
    unit = _DAYS if not first[1] else _MICROSECONDS if any('.' in v for v in values) else _SECONDS
    step = {_DAYS: datetime.timedelta(days=1), _SECONDS: datetime.timedelta(seconds=1),
            _MICROSECONDS: datetime.timedelta(microseconds=1)}[unit]
    counts = []
    for value in values:
        match = _ISO.fullmatch(value)
        if not match or (match[3] or '') != suffix or bool(match[1]) != (unit != _DAYS):
            return None
        counts.append((datetime.datetime.fromisoformat(value[:len(value) - len(suffix)]) - _EPOCH) // step)
    if all(abs(c) < _SAFE_INT for c in counts) and all(
        _time_text(c, unit) + suffix == v for c, v in zip(counts, values)
    ):
        return unit, suffix, counts
    return None


def _time_text(count: int, unit: int) -> str:
    """The text chart.js writes back for *count* units since 1970."""
    if unit == _DAYS:
        return (_EPOCH + datetime.timedelta(days=count)).date().isoformat()
    step = datetime.timedelta(seconds=1) if unit == _SECONDS else datetime.timedelta(microseconds=1)
    return (_EPOCH + count * step).isoformat()


def _write_deltas(buf: bytearray, ints: list[int]) -> None:
    """A count, then zigzag-coded differences between consecutive integers."""
    _write_uvarint(buf, len(ints))
    for previous, current in zip([0, *ints], ints):
        delta = current - previous
        _write_uvarint(buf, delta * 2 if delta >= 0 else -delta * 2 - 1)


def _write_uvarint(buf: bytearray, value: int) -> None:
    while value > 0x7F:
        buf.append((value & 0x7F) | 0x80)
        value >>= 7
    buf.append(value)


def _write_string(buf: bytearray, s: str) -> None:
    encoded = s.encode('utf-8')
    _write_uvarint(buf, len(encoded))
    buf += encoded


def _z85(data: bytes) -> str:
    """Z85 without padding: a trailing chunk of n bytes becomes n + 1 digits."""
    digits = []
    for i in range(0, len(data), 4):
        chunk = data[i:i + 4]
        n = int.from_bytes(chunk, 'big')
        digits += (chr(_Z85[n // 85 ** j % 85]) for j in range(len(chunk), -1, -1))
    return ''.join(digits)
