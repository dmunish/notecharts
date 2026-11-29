"""Colour palettes: ``palette`` and ``gradient`` return plain ECharts values; ``browse_palettes`` shows them."""

from ._browser import browse_palettes
from ._catalog import PaletteName
from ._palette import gradient, palette

__all__ = ['palette', 'gradient', 'browse_palettes', 'PaletteName']
