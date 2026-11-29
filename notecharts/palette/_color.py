"""CSS colour strings to and from RGB floats in [0, 1]."""

from __future__ import annotations

import colorsys
import re

RGB = tuple[float, float, float]

_FUNCTION = re.compile(r'(rgba?)\((.*)\)')


def parse(color: str) -> RGB:
    """``#RGB``, ``#RGBA``, ``#RRGGBB``, ``#RRGGBBAA``, ``rgb()`` or ``rgba()``. Alpha is ignored."""
    text = color.strip().lower()
    try:
        if text.startswith('#'):
            digits = text[1:]
            if len(digits) in (3, 4):
                digits = ''.join(d * 2 for d in digits)
            if len(digits) in (6, 8):
                return tuple(int(digits[i:i + 2], 16) / 255 for i in (0, 2, 4))
        elif match := _FUNCTION.fullmatch(text):
            values = [float(v) for v in match[2].split(',')]
            if len(values) == len(match[1]) and all(0 <= v <= 255 for v in values[:3]):
                return tuple(v / 255 for v in values[:3])
    except ValueError:
        pass
    raise ValueError(f'Invalid color {color!r}. Expected #RGB, #RRGGBB, #RRGGBBAA, rgb() or rgba().')


def to_css(rgb: RGB, alpha: float = 1.0) -> str:
    """``#rrggbb``, or ``rgba(...)`` when *alpha* < 1."""
    r, g, b = (round(c * 255) for c in rgb)
    return f'rgba({r}, {g}, {b}, {alpha:g})' if alpha < 1 else f'#{r:02x}{g:02x}{b:02x}'


def adjust(rgb: RGB, lighten: float, saturate: float) -> RGB:
    """Shift HSV value and saturation by the given amounts, clamped to [0, 1]."""
    if not lighten and not saturate:
        return rgb
    # Snap to 8-bit first: float noise would give near-greys an arbitrary hue.
    h, s, v = colorsys.rgb_to_hsv(*(round(c * 255) / 255 for c in rgb))
    return colorsys.hsv_to_rgb(h, _clamp(s + saturate), _clamp(v + lighten))


def _clamp(x: float) -> float:
    return min(max(x, 0.0), 1.0)
