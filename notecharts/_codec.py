from __future__ import annotations

import math
import struct
from typing import Any

import zstandard as zstd

_Z85_ENC = b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#'

# Shapes of a columnar table.
_FLAT, _ROWS, _OBJECTS = 0, 1, 2
# Column encodings.
_SCALED, _FLOAT64, _STRING = 0, 1, 2

_MIN_ROWS = 4
_MAX_SCALE = 6
_SAFE_INT = 2 ** 51  # deltas stay below 2**52 and their zigzag below 2**53 (JS-safe)


def z85_encode(data: bytes) -> str:
    chars: list[str] = []
    for i in range(0, len(data), 4):
        chunk = data[i:i + 4]
        n = int.from_bytes(chunk, 'big')
        for j in range(len(chunk), -1, -1):
            chars.append(chr(_Z85_ENC[(n // 85 ** j) % 85]))
    return ''.join(chars)


def compress(text: str, columnar_blob: bytes = b'') -> str:
    """zstd + Z85 a JSON skeleton and its columnar blob into a JS string literal."""
    packed = struct.pack('<I', len(text.encode('utf-8'))) + text.encode('utf-8') + columnar_blob
    return f"'{z85_encode(zstd.compress(packed, 6))}'"


def extract_columnar(obj: Any) -> tuple[Any, bytes]:
    """Return a copy of *obj* with large homogeneous ``data``/``source`` arrays
    replaced by ``@@C<i>@@`` markers, plus the binary blob holding them."""
    blob = bytearray()
    count = 0

    def walk(node: Any) -> Any:
        nonlocal count
        if isinstance(node, list):
            return [walk(item) for item in node]
        if not isinstance(node, dict):
            return node
        out = {}
        for key, value in node.items():
            table = _as_table(value) if key in ('data', 'source') else None
            if table is None:
                out[key] = walk(value)
            else:
                _encode_table(blob, *table)
                out[key] = f'@@C{count}@@'
                count += 1
        return out

    skeleton = walk(obj)
    if not count:
        return skeleton, b''
    header = bytearray()
    _write_uvarint(header, count)
    return skeleton, bytes(header + blob)


def _as_table(data: Any) -> tuple[int, list[str], list[list]] | None:
    """Split *data* into columns if every column is all-numbers or all-strings."""
    if not isinstance(data, list) or len(data) < _MIN_ROWS:
        return None
    first = data[0]
    if isinstance(first, list):
        width = len(first)
        if not all(isinstance(row, list) and len(row) == width for row in data):
            return None
        shape, keys, columns = _ROWS, [], [list(col) for col in zip(*data)]
    elif isinstance(first, dict):
        keys = list(first)
        if not all(isinstance(k, str) for k in keys):
            return None
        if not all(isinstance(row, dict) and row.keys() == first.keys() for row in data):
            return None
        shape, columns = _OBJECTS, [[row[k] for row in data] for k in keys]
    else:
        shape, keys, columns = _FLAT, [], [data]
    if not columns or not all(_is_number_column(c) or _is_string_column(c) for c in columns):
        return None
    return shape, keys, columns


def _is_number_column(col: list) -> bool:
    return all(
        isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        for x in col
    )


def _is_string_column(col: list) -> bool:
    return all(isinstance(x, str) for x in col)


def _encode_table(buf: bytearray, shape: int, keys: list[str], columns: list[list]) -> None:
    buf.append(shape)
    _write_uvarint(buf, len(columns))
    for key in keys:
        _write_string(buf, key)
    _write_uvarint(buf, len(columns[0]))
    for col in columns:
        if _is_string_column(col):
            _encode_string_column(buf, col)
        else:
            _encode_number_column(buf, col)


def _encode_number_column(buf: bytearray, values: list) -> None:
    """Scaled-int deltas when a decimal scale reproduces every value exactly,
    raw float64 otherwise. Lossless either way."""
    for k in range(_MAX_SCALE + 1):
        scale = 10 ** k
        ints = [round(v * scale) for v in values]
        if all(abs(i) < _SAFE_INT and i / scale == v for i, v in zip(ints, values)):
            buf.extend((_SCALED, k))
            prev = 0
            for i in ints:
                _write_uvarint(buf, _zigzag(i - prev))
                prev = i
            return
    buf.append(_FLOAT64)
    buf.extend(struct.pack(f'<{len(values)}d', *values))


def _encode_string_column(buf: bytearray, values: list[str]) -> None:
    index = {s: i for i, s in enumerate(dict.fromkeys(values))}
    buf.append(_STRING)
    _write_uvarint(buf, len(index))
    for s in index:
        _write_string(buf, s)
    for v in values:
        _write_uvarint(buf, index[v])


def _zigzag(n: int) -> int:
    return n * 2 if n >= 0 else -n * 2 - 1


def _write_uvarint(buf: bytearray, value: int) -> None:
    while value > 0x7F:
        buf.append((value & 0x7F) | 0x80)
        value >>= 7
    buf.append(value)


def _write_string(buf: bytearray, s: str) -> None:
    encoded = s.encode('utf-8')
    _write_uvarint(buf, len(encoded))
    buf.extend(encoded)
