from __future__ import annotations

import html
import os
import uuid
from pathlib import Path
from typing import Literal, get_args

from IPython.display import HTML, Image, display

from ._assets import LIBRARIES, local_libraries
from ._codec import compress as compressed
from ._export import render_image
from .js import to_js, to_json, to_plain
from .option import Option

Renderer = Literal['canvas', 'svg']
Theme = Literal['light', 'dark']
Format = Literal['html', 'png', 'jpeg', 'svg']
DisplayMode = Literal['interactive', 'static']

_SCRIPT = Path(__file__).with_name('chart.js').read_text(encoding='utf-8')


class Chart:
    """An Apache ECharts chart, written with the options exactly as in the ECharts docs.

    Shows itself when it is a cell's last expression; see also :meth:`display` and
    :meth:`save`. ``fontFamily`` values are loaded from Google Fonts automatically.

    Args:
        options: The ECharts option dict. It is copied, never modified.
        width: CSS width of the chart; numbers are pixels.
        height: CSS height of the chart; numbers are pixels.
        renderer: ``"canvas"`` or ``"svg"``.
        theme: ``"light"`` or ``"dark"``.
        devicePixelRatio: Pixel density of the chart and of exported images.
        maps: Map name to GeoJSON, registered for ``geo`` and ``map`` series.
        compress: Compress the data embedded in the notebook.
    """

    def __init__(
        self,
        options: Option,
        width: str | int = '99%',
        height: str | int = '500px',
        renderer: Renderer = 'canvas',
        theme: Theme = 'light',
        devicePixelRatio: float = 1,
        maps: dict | None = None,
        compress: bool = True,
    ):
        if not isinstance(options, dict):
            raise TypeError(f'Chart options must be a dict, got {type(options).__name__}.')
        if maps is not None and not isinstance(maps, dict):
            raise TypeError(f'Chart maps must be a dict or None, got {type(maps).__name__}.')
        self.options = to_plain(options)
        self.maps = to_plain(maps or {})
        self.width = _css_size(width)
        self.height = _css_size(height)
        self.renderer = _choice(renderer, Renderer, 'renderer')
        self.theme = _choice(theme, Theme, 'theme')
        self.devicePixelRatio = devicePixelRatio
        self.compress = compress
        if self.theme == 'light':
            self.options.setdefault('backgroundColor', 'white')

    def display(self, mode: DisplayMode = 'interactive') -> None:
        """Show the chart: ``"interactive"``, or ``"static"`` for a PNG made by :meth:`save`."""
        if _choice(mode, DisplayMode, 'mode') == 'interactive':
            display(HTML(self._html()))
        else:
            display(Image(self.save('png'), width=_pixels(self.width), height=_pixels(self.height)))

    def save(self, format: Format | None = None, path: str | os.PathLike | None = None) -> bytes | None:
        """Export as ``"html"``, ``"png"``, ``"jpeg"`` or ``"svg"``.

        The format defaults to *path*'s suffix, else PNG. Images are drawn by a local headless
        Chromium-based browser (set ``NOTECHARTS_BROWSER`` to choose one). Returns the bytes,
        or writes them to *path* and returns None.
        """
        if format is None:
            format = Path(path).suffix.lstrip('.') if path else 'png'
        format = _choice(format, Format, 'format')
        data = self._html().encode() if format == 'html' else render_image(self._html(export=format))
        if path is None:
            return data
        Path(path).write_bytes(data)
        return None

    def _repr_html_(self) -> str:
        return self._html()

    def _html(self, export: str | None = None) -> str:
        """The chart as an HTML fragment, or with *export* as a page that publishes that image."""
        tree = {'options': self.options, 'maps': self.maps}
        config = {
            'id': f'notecharts-{uuid.uuid4().hex}',
            'libraries': LIBRARIES if export is None else local_libraries(),
            'theme': self.theme,
            # The SVG renderer ignores getDataURL's type, so raster images need canvas.
            'renderer': self.renderer if export is None else ('svg' if export == 'svg' else 'canvas'),
            'devicePixelRatio': self.devicePixelRatio,
            'export': export,
        }
        style = html.escape(f'width:{self.width};height:{self.height}')
        return (
            f'<div id="{config["id"]}" style="{style}"></div>\n'
            f'<script>\n({_SCRIPT})({to_json(config)}, '
            f'{compressed(tree) if self.compress else to_js(tree)});\n</script>'
        )


def _choice(value: str, allowed: type, name: str) -> str:
    normalized = value.strip().lower()
    if normalized not in get_args(allowed):
        raise ValueError(f'Invalid {name} {value!r}. Supported: {", ".join(get_args(allowed))}.')
    return normalized


def _css_size(value: str | int | float) -> str:
    return f'{value}px' if isinstance(value, (int, float)) else value.strip()


def _pixels(size: str) -> int | None:
    return int(float(size[:-2])) if size.endswith('px') else None
