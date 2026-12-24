"""Compact payload encoding; ``decode`` in chart.js is the inverse.

Payload: base64(deflate([kind][u32 length][text][tables])). The text is the tree with each large,
column-typed ``data``/``source`` array replaced by an ``@@C<i>@@`` marker; ``tables`` is a
uvarint count followed by those arrays, column by column. The text is JSON, or JavaScript when
the tree holds ``JS`` values (kind ``_JAVASCRIPT``), which is the only case that needs ``eval``.

A column is: kind byte, the positions of its nulls, then its other values. Numbers are
delta-coded integers at the smallest exact decimal scale (else float64), strings are
dictionary-coded, and ISO timestamps (as ``to_plain`` writes them) are delta-coded counts of
days, seconds or microseconds, re-formatted to the identical text in the browser. Base64 is
safe in a ``<script>`` as it is, unlike Z85, whose ``<``, ``>`` and ``&`` would each need escaping.
"""

from __future__ import annotations

import base64
import datetime
import math
import re
import struct
import zlib
from itertools import chain, repeat
from operator import eq, floordiv, itemgetter, mul, sub, truediv
from typing import Any

from .js import DATA_KEYS, to_js, to_json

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
# Timestamp shapes as to_plain writes them (isoformat()), digits as 0, by unit; an offset may follow.
_DIGITS = str.maketrans('123456789', '000000000')
_SHAPES = {_DAYS: {'0000-00-00'}, _SECONDS: {'0000-00-00T00:00:00'},
           _MICROSECONDS: {'0000-00-00T00:00:00', '0000-00-00T00:00:00.000000'}}
_STEPS = {_DAYS: datetime.timedelta(days=1), _SECONDS: datetime.timedelta(seconds=1),
          _MICROSECONDS: datetime.timedelta(microseconds=1)}
_OFFSET = re.compile(r'[+-]\d{2}:\d{2}', re.ASCII)
_SAMPLE = 64


def compress(tree: Any) -> tuple[str, set[str]]:
    """*tree* as a JS string literal holding the compressed payload, and the parts of the decoder it takes."""
    tables: list[bytes] = []
    kinds: set[int] = set()
    tree = _extract_tables(tree, tables, kinds)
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
    literal = to_json(base64.b64encode(deflate.compress(packed) + deflate.flush()).decode('ascii'))
    return literal, ({'tables'} if tables else set()) | ({'times'} if _TIME in kinds else set())


def _extract_tables(node: Any, tables: list[bytes], kinds: set[int]) -> Any:
    """A copy of *node* with column-typed arrays moved into *tables*, and their columns' kinds into *kinds*."""
    if isinstance(node, list):
        # Lists of plain values, or of lists of them (a GeoJSON ring), are shared, not copied, and
        # checked in one pass rather than a call per item.
        if not any(map(isinstance, node, repeat((dict, list)))) or all(map(isinstance, node, repeat(list))) and not any(
            map(isinstance, chain.from_iterable(node), repeat((dict, list)))
        ):
            return node
        return [_extract_tables(item, tables, kinds) if isinstance(item, (dict, list)) else item for item in node]
    if not isinstance(node, dict):
        return node
    out = {}
    for key, value in node.items():
        table = _encode_table(value, kinds) if key in DATA_KEYS else None
        if table is None:
            out[key] = _extract_tables(value, tables, kinds) if isinstance(value, (dict, list)) else value
        else:
            out[key] = f'@@C{len(tables)}@@'
            tables.append(table)
    return out


def _encode_table(data: Any, kinds: set[int]) -> bytes | None:
    """Columnar bytes for *data*, or None unless every column holds only numbers or only
    strings (plus nulls)."""
    if not isinstance(data, list) or len(data) < _MIN_ROWS:
        return None
    first, keys = data[0], []
    if isinstance(first, list):
        if not all(map(isinstance, data, repeat(list))) or len(set(map(len, data))) != 1:
            return None
        shape, columns = _ROWS, [list(column) for column in zip(*data)]
    elif isinstance(first, dict):
        keys = list(first)
        if not all(isinstance(k, str) for k in keys) or not all(map(isinstance, data, repeat(dict))) or len(
            set(map(len, data))
        ) != 1:
            return None
        try:  # rows of one length that all hold the first row's keys have the same keys
            shape, columns = _OBJECTS, [list(map(itemgetter(k), data)) for k in keys]
        except KeyError:
            return None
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
        if not _write_column(buf, column, kinds):
            return None
    return bytes(buf)


def _write_column(buf: bytearray, column: list, kinds: set[int]) -> bool:
    nulls = [i for i, v in enumerate(column) if v is None] if None in column else []
    encoded = _encode_values([v for v in column if v is not None] if nulls else column)
    if encoded is None:
        return False
    kind, body = encoded
    kinds.add(kind)
    buf.append(kind)
    _write_deltas(buf, nulls)
    buf += body
    return True


def _encode_values(values: list) -> tuple[int, bytearray] | None:
    """(kind, bytes) for a column's non-null values, or None if they mix types."""
    body = bytearray()
    types = set(map(type, values))
    if types and all(issubclass(t, str) for t in types):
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
        _write_uvarints(body, list(map(index.__getitem__, values)))
        return _STRING, body
    if not all(issubclass(t, (int, float)) and not issubclass(t, bool) for t in types) or not (
        math.isfinite(sum(values)) or all(map(math.isfinite, values))  # a sum can overflow
    ):
        return None
    # The smallest decimal scale that reproduces every value exactly, else raw float64. A scale
    # that fits the column fits any sample of it, so a sample rules out the others cheaply.
    sample = values[::max(1, len(values) // _SAMPLE)]
    for decimals in range(_MAX_DECIMALS + 1):
        if (ints := _scaled(sample, decimals)) is not None and (ints := _scaled(values, decimals)) is not None:
            body.append(decimals)
            _write_deltas(body, ints)
            return _SCALED, body
    return _FLOAT64, bytearray(struct.pack(f'<{len(values)}d', *values))


def _scaled(values: list, decimals: int) -> list[int] | None:
    """*values* as integers at *decimals* decimal places, if that is exact and JS-safe."""
    scale = 10 ** decimals
    try:
        ints = list(map(round, map(mul, values, repeat(scale))))
    except OverflowError:  # scaled past the largest float
        return None
    exact = all(map(eq, map(truediv, ints, repeat(scale)), values))
    return ints if exact and (not ints or -_SAFE_INT < min(ints) and max(ints) < _SAFE_INT) else None


def _as_times(values: list[str]) -> tuple[int, str, list[int]] | None:
    """(unit, timezone suffix, counts since 1970) if every value is an ISO timestamp of one
    shape that chart.js rebuilds to exactly the same text, else None.

    The values' shapes are checked all at once, by translating every digit to 0, and
    fromisoformat parses them: both run in C. The shape fixes every field's width, so a real date
    or time in it formats back unchanged. The exceptions are a zero fraction, which isoformat() and
    chart.js leave out, and hour 24, which a newer fromisoformat may read as the next midnight."""
    first, text = values[0], '\n'.join(values)
    suffix = first[-6:] if len(first) in (25, 32) else ''
    unit = _DAYS if len(first) == 10 else _MICROSECONDS if '.' in text else _SECONDS
    shapes = {shape + suffix.translate(_DIGITS) for shape in _SHAPES[unit]}
    if suffix and not (_OFFSET.fullmatch(suffix) and text.count(suffix) == len(values)) or not (
        set(text.translate(_DIGITS).split('\n')) <= shapes
    ) or '.000000' in text or 'T24' in text:
        return None
    parse = datetime.date.fromisoformat if unit == _DAYS else datetime.datetime.fromisoformat
    try:
        epoch = parse('1970-01-01' if unit == _DAYS else '1970-01-01T00:00:00' + suffix)
        counts = list(map(floordiv, map(sub, map(parse, values), repeat(epoch)), repeat(_STEPS[unit])))
    except ValueError:  # not a real date or time, such as February 30th
        return None
    return (unit, suffix, counts) if -_SAFE_INT < min(counts) and max(counts) < _SAFE_INT else None


def _write_deltas(buf: bytearray, ints: list[int]) -> None:
    """A count, then zigzag-coded differences between consecutive integers."""
    _write_uvarint(buf, len(ints))
    _write_uvarints(buf, [d * 2 if d >= 0 else -d * 2 - 1 for d in map(sub, ints, [0, *ints])])


def _write_uvarints(buf: bytearray, values: list[int]) -> None:
    if not values or max(values) < 0x80:  # one byte each, as in most regular series
        buf += bytes(values)
        return
    append = buf.append
    for value in values:
        while value > 0x7F:
            append((value & 0x7F) | 0x80)
            value >>= 7
        append(value)


def _write_uvarint(buf: bytearray, value: int) -> None:
    _write_uvarints(buf, [value])


def _write_string(buf: bytearray, s: str) -> None:
    encoded = s.encode('utf-8')
    _write_uvarint(buf, len(encoded))
    buf += encoded

