"""Colour palettes: ``Palette`` samples colours, ``PaletteBrowser`` shows them."""

from ._browser import PaletteBrowser
from ._catalog import PaletteName
from ._color import ColorFormat
from ._palette import Palette

__all__ = ['Palette', 'PaletteBrowser', 'PaletteName', 'ColorFormat']
