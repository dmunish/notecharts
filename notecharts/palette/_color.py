"""Colour strings to and from RGB floats in [0, 1]."""

from __future__ import annotations

import colorsys
import re
from typing import Literal

RGB = tuple[float, float, float]
ColorFormat = Literal['hex', 'hsv', 'rgb', 'rgba']

_FUNCTION = re.compile(r'(rgba?|hsv)\((.*)\)')


def parse(color: str) -> RGB:
    """``#RGB``, ``#RRGGBB(AA)``, ``rgb(r, g, b)``, ``rgba(r, g, b, a)`` or ``hsv(h, s, v)``
    (h in degrees, s and v in percent). Alpha is ignored."""
    text = color.strip().lower()
    try:
        if text.startswith('#'):
            digits = text[1:]
            if len(digits) in (3, 4):
                digits = ''.join(d * 2 for d in digits)
            if len(digits) in (6, 8):
                return tuple(int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4))
        elif match := _FUNCTION.fullmatch(text):
            kind, values = match[1], [float(v) for v in match[2].split(',')]
            if kind == 'hsv' and len(values) == 3:
                h, s, v = values
                if 0 <= h <= 360 and 0 <= s <= 100 and 0 <= v <= 100:
                    return colorsys.hsv_to_rgb(h / 360, s / 100, v / 100)
            elif len(values) == len(kind) and all(0 <= v <= 255 for v in values[:3]):
                return tuple(v / 255 for v in values[:3])
    except ValueError:
        pass
    raise ValueError(
        f'Invalid color {color!r}. Expected #RGB, #RRGGBB, #RRGGBBAA, rgb(), rgba() or hsv().'
    )


def to_string(rgb: RGB, format: ColorFormat, alpha: float = 1.0) -> str:
    """Hex gains an alpha byte and rgb/rgba become ``rgba()`` only when *alpha* < 1."""
    if format == 'hsv':
        h, s, v = colorsys.rgb_to_hsv(*rgb)
        return f'hsv({h * 360:.1f}, {s * 100:.1f}, {v * 100:.1f})'
    r, g, b = (round(c * 255) for c in rgb)
    if format == 'hex':
        return f'#{r:02x}{g:02x}{b:02x}' + (f'{round(alpha * 255):02x}' if alpha < 1 else '')
    return f'rgba({r}, {g}, {b}, {alpha:.2f})' if alpha < 1 else f'rgb({r}, {g}, {b})'


def adjust(rgb: RGB, value: float | str | None, saturation: float | str | None) -> RGB:
    """Set or (with a ``'+0.2'``-style string) shift HSV value and saturation."""
    if value is None and saturation is None:
        return rgb
    # Snap to 8-bit first: float noise would give near-greys an arbitrary hue.
    h, s, v = colorsys.rgb_to_hsv(*(round(c * 255) / 255 for c in rgb))
    return colorsys.hsv_to_rgb(h, _apply(s, saturation), _apply(v, value))


def _apply(current: float, spec: float | str | None) -> float:
    if spec is None:
        return current
    if isinstance(spec, str):
        return min(max(current + float(spec), 0.0), 1.0)
    return spec
