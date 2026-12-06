"""CSS colour strings to and from RGBA floats in [0, 1]."""

from __future__ import annotations

import colorsys
import re

RGBA = tuple[float, float, float, float]

_FUNCTION = re.compile(r'(rgba?)\((.*)\)')


def parse(color: str) -> RGBA:
    """``#RGB``, ``#RGBA``, ``#RRGGBB``, ``#RRGGBBAA``, ``rgb()`` or ``rgba()``."""
    text = color.strip().lower()
    try:
        if text.startswith('#'):
            digits = text[1:]
            if len(digits) in (3, 4):
                digits = ''.join(d * 2 for d in digits)
            if len(digits) in (6, 8):
                return (*(int(digits[i:i + 2], 16) / 255 for i in range(0, len(digits), 2)), 1.0)[:4]
        elif match := _FUNCTION.fullmatch(text):
            values = [float(v) for v in match[2].split(',')]
            *rgb, alpha = values if match[1] == 'rgba' else [*values, 1.0]
            if len(rgb) == 3 and all(0 <= v <= 255 for v in rgb) and 0 <= alpha <= 1:
                return (*(v / 255 for v in rgb), alpha)
    except ValueError:
        pass
    raise ValueError(f'Invalid color {color!r}. Expected #RGB, #RRGGBB, #RRGGBBAA, rgb() or rgba().')


def to_css(color: RGBA, alpha: float = 1.0) -> str:
    """``#rrggbb``, or ``rgba(...)`` when the colour's alpha times *alpha* is below 1."""
    r, g, b = (round(c * 255) for c in color[:3])
    a = round(color[3] * alpha, 3)
    return f'rgba({r}, {g}, {b}, {a:g})' if a < 1 else f'#{r:02x}{g:02x}{b:02x}'


def adjust(color: RGBA, lighten: float, saturate: float) -> RGBA:
    """Shift HSV value and saturation by the given amounts, clamped to [0, 1]."""
    if not lighten and not saturate:
        return color
    # Snap to 8-bit first: float noise would give near-greys an arbitrary hue.
    h, s, v = colorsys.rgb_to_hsv(*(round(c * 255) / 255 for c in color[:3]))
    return (*colorsys.hsv_to_rgb(h, _clamp(s + saturate), _clamp(v + lighten)), color[3])


def _clamp(x: float) -> float:
    return min(max(x, 0.0), 1.0)
