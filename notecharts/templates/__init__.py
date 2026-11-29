"""Ready-made charts with a shared look; each is a ``Chart`` built from plain data."""

from .bar import Bar
from .line import Line
from .pie import Pie
from .radar import Radar
from .scatter import Scatter

__all__ = ['Bar', 'Line', 'Pie', 'Radar', 'Scatter']
