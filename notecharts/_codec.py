"""Compact payload encoding; ``decode`` in chart.js is the inverse.

Payload: Z85(zstd([u32 length][JS text][tables])). The JS text is the tree with each large,
homogeneous ``data``/``source`` array replaced by an ``@@C<i>@@`` marker; ``tables`` is a
uvarint count followed by those arrays, column by column.
"""

from __future__ import annotations

import math
import struct
from typing import Any

import zstandard as zstd

from .js import to_js, to_json

_Z85 = b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#'

# Table shapes and column kinds, mirrored in chart.js.
_FLAT, _ROWS, _OBJECTS = 0, 1, 2
_SCALED, _FLOAT64, _STRING = 0, 1, 2

_MIN_ROWS = 4
_MAX_DECIMALS = 6
_SAFE_INT = 2 ** 51  # deltas < 2**52, so zigzagged values stay JS-safe (< 2**53)


def compress(tree: Any) -> str:
    """*tree* as a JS string literal holding the compressed payload."""
    tables: list[bytes] = []
    text = to_js(_extract_tables(tree, tables)).encode('utf-8')
    packed = bytearray(struct.pack('<I', len(text)) + text)
    _write_uvarint(packed, len(tables))
    for table in tables:
        packed += table
    return to_json(_z85(zstd.compress(bytes(packed), 6)))


def _extract_tables(node: Any, tables: list[bytes]) -> Any:
    """A copy of *node* with columnar-encodable arrays moved into *tables*."""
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
    """Columnar bytes for *data*, or None unless every column is all numbers or all strings."""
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
    if not columns or not all(_is_numbers(c) or _is_strings(c) for c in columns):
        return None

    buf = bytearray([shape])
    _write_uvarint(buf, len(columns))
    for key in keys:
        _write_string(buf, key)
    _write_uvarint(buf, len(data))
    for column in columns:
        (_write_strings if _is_strings(column) else _write_numbers)(buf, column)
    return bytes(buf)


def _is_numbers(column: list) -> bool:
    return all(
        isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        for x in column
    )


def _is_strings(column: list) -> bool:
    return all(isinstance(x, str) for x in column)


def _write_numbers(buf: bytearray, values: list) -> None:
    """Delta-coded integers at the smallest decimal scale that reproduces every value
    exactly, else raw float64. Lossless either way."""
    for decimals in range(_MAX_DECIMALS + 1):
        scale = 10 ** decimals
        ints = [round(v * scale) for v in values]
        if all(abs(i) < _SAFE_INT and i / scale == v for i, v in zip(ints, values)):
            buf += bytes((_SCALED, decimals))
            for previous, current in zip([0, *ints], ints):
                delta = current - previous
                _write_uvarint(buf, delta * 2 if delta >= 0 else -delta * 2 - 1)  # zigzag
            return
    buf.append(_FLOAT64)
    buf += struct.pack(f'<{len(values)}d', *values)


def _write_strings(buf: bytearray, values: list[str]) -> None:
    index = {s: i for i, s in enumerate(dict.fromkeys(values))}
    buf.append(_STRING)
    _write_uvarint(buf, len(index))
    for s in index:
        _write_string(buf, s)
    for v in values:
        _write_uvarint(buf, index[v])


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
