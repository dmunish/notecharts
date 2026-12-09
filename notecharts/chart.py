from __future__ import annotations

import base64
import hashlib
import html
import os
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, get_args

from ._assets import FONT_WEIGHTS, LIBRARIES, Source, font_stylesheet, library_urls
from ._codec import compress
from ._export import render_image, render_video
from ._video import encode
from .js import to_json, to_plain
from .option import Option
from .themes import THEMES, ThemeName

if TYPE_CHECKING:
    from .widget import ChartWidget

Renderer = Literal['canvas', 'svg']
ImageFormat = Literal['png', 'jpeg', 'svg']
VideoFormat = Literal['gif', 'mp4', 'webp']
SaveFormat = Literal['html', ImageFormat, VideoFormat]

_SCRIPT = Path(__file__).with_name('chart.js').read_text(encoding='utf-8')
_PAGE = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
</head>
<body>
{}
</body>
</html>
'''
_GENERIC_FONTS = {'serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui', 'ui-serif',
                  'ui-sans-serif', 'ui-monospace', 'ui-rounded', 'math', 'emoji', 'fangsong',
                  'inherit', 'initial', 'unset'}
_PIXEL_RATIOS = {None: None, 'video': 1}  # None: ECharts takes the screen's
_GL_COMPONENTS = {'globe', 'geo3D', 'mapbox3D', 'grid3D'}
_GEOJSON_TYPES = {'FeatureCollection', 'Feature', 'GeometryCollection', 'Point', 'MultiPoint',
                  'LineString', 'MultiLineString', 'Polygon', 'MultiPolygon'}


class Chart:
    """An Apache ECharts chart; *options* are written as in the ECharts docs.

    A chart shows itself as a cell's last expression (or with ``display(chart)``).

    Args:
        options: The ECharts option dict. It is copied, never modified. Python values may stand
            in for the JSON ECharts expects: DataFrames as rows (for ``dataset.source``),
            numpy/pandas arrays as lists, dates as ISO strings, NaN as ``null``, and GeoJSON or a
            GeoDataFrame wherever a map name goes (``"map": geojson``). Use ``JS`` for
            JavaScript functions.
        width: CSS width; numbers are pixels.
        height: CSS height; numbers are pixels.
        theme: a built-in theme name (``ThemeName``: one of notecharts' looks, such as
            ``"notecharts"`` (the default), ``"editorial"`` or ``"paper"``, or stock ECharts'
            ``"light"`` and ``"dark"``), or an ECharts theme object (e.g. from the ECharts Theme
            Builder).
        renderer: ``"canvas"`` or ``"svg"``.
        pixel_ratio: Pixel density of the chart and everything exported from it. By default the
            screen's own in the notebook, 2 for images and 1 for videos, whose every frame costs
            time in proportion to its pixels.
    """

    def __init__(
        self,
        options: Option | dict[str, Any],
        *,
        width: str | int = '100%',
        height: str | int = 500,
        theme: ThemeName | dict = 'notecharts',
        renderer: Renderer = 'canvas',
        pixel_ratio: float | None = None,
    ):
        if not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        if not isinstance(theme, dict):
            _choice(theme, ThemeName, 'theme')
        self._maps: dict[str, Any] = {}
        self.options = self._name_maps(to_plain(options))
        self.width = _css_size(width)
        self.height = _css_size(height)
        self.theme = theme
        self.renderer = _choice(renderer, Renderer, 'renderer')
        self.pixel_ratio = pixel_ratio

    def to_html(self) -> str:
        """The chart as an HTML fragment (a ``<div>`` and a ``<script>``). It loads ECharts and the
        fonts from the internet, unless ``NOTECHARTS_OFFLINE`` is set: then it embeds them."""
        return self._html()

    def to_image(self, format: ImageFormat = 'png') -> Image:
        """Render with a local headless Chromium-based browser (``NOTECHARTS_BROWSER`` picks
        one). Returns the image bytes, which also show the image as a cell's last expression."""
        format = _choice(format, ImageFormat, 'format')
        return Image(render_image(_PAGE.format(self._html(export=format))), format, self.width, self.height)

    def to_video(self, format: VideoFormat = 'gif', *, fps: float = 25, duration: float | None = None) -> Video:
        """Record the chart's animation (its entry, a playing timeline) frame by frame with
        a local headless browser, and encode it with ffmpeg (``pip install "notecharts[video]"``, or
        ffmpeg on ``PATH``). It runs for *duration* seconds, or by default until the animation has
        finished and then a second more. Returns the file's bytes, which also play as a cell's last
        expression."""
        format = _choice(format, VideoFormat, 'format')
        if fps <= 0 or duration is not None and duration <= 0:
            raise ValueError('fps and duration must be positive.')
        page = _PAGE.format(self._html(export='video'))
        data = encode(format, fps, lambda: render_video(page, fps, duration))
        return Video(data, format, self.width, self.height)

    def save(self, path: str | os.PathLike, format: SaveFormat | None = None, *,
             fps: float = 25, duration: float | None = None) -> None:
        """Write the chart to *path* as an image, a video (``fps`` and ``duration`` as in
        ``to_video``), or an HTML page that embeds ECharts and the fonts, so it opens offline. The
        format defaults to *path*'s suffix."""
        format = _choice(format or Path(path).suffix.lstrip('.').lower(), SaveFormat, 'format')
        if format == 'html':
            data = _PAGE.format(self._html(source='inline')).encode()
        elif format in get_args(VideoFormat):
            data = self.to_video(format, fps=fps, duration=duration)
        else:
            data = self.to_image(format)
        Path(path).write_bytes(data)

    def _repr_html_(self) -> str:
        return self.to_html()

    def _name_maps(self, node: Any) -> Any:
        """Replace GeoJSON values by names, as ECharts expects, keeping each map once. ``data`` and
        ``source`` hold data, not options, so they are left as they are."""
        if isinstance(node, list):
            return [self._name_maps(item) if isinstance(item, (dict, list)) else item for item in node]
        if not isinstance(node, dict):
            return node
        if isinstance(node.get('type'), str) and node['type'] in _GEOJSON_TYPES:
            name = 'geojson-' + hashlib.sha1(to_json(node).encode()).hexdigest()[:12]
            self._maps[name] = node
            return name
        return {key: self._name_maps(value) if isinstance(value, (dict, list)) and key not in ('data', 'source')
                else value for key, value in node.items()}

    def widget(self) -> ChartWidget:
        """The chart as a live widget (needs ``pip install "notecharts[widget]"``): ``update()``
        it with new options, which ECharts animates to, and read the last click from ``clicked``."""
        from .widget import ChartWidget
        return ChartWidget(self)

    def _config(self, export: str | None = None, source: Source | None = None) -> dict[str, Any]:
        source = source or ('cache' if export else 'inline' if _offline() else 'cdn')
        theme = THEMES[self.theme] if isinstance(self.theme, str) else to_plain(self.theme)
        families = _font_families(self.options, theme)
        names = [name for name in LIBRARIES if name != 'echarts-gl' or _uses_gl(self.options)]
        return {
            'id': f'notecharts-{uuid.uuid4().hex}',
            'libraries': library_urls(names, source),
            'theme': theme,
            'fonts': {
                'stylesheet': font_stylesheet(families, source),
                'families': families, 'weights': FONT_WEIGHTS,
            } if families else None,
            # The SVG renderer ignores getDataURL's type, so raster images need canvas.
            'renderer': self.renderer if export is None else ('svg' if export == 'svg' else 'canvas'),
            'devicePixelRatio': self.pixel_ratio or _PIXEL_RATIOS.get(export, 2),
            'export': export,
        }

    def _payload(self) -> str:
        return compress({'options': self.options, 'maps': self._maps})

    def _html(self, export: str | None = None, source: Source | None = None) -> str:
        config = self._config(export, source)
        style = html.escape(f'width:{self.width};height:{self.height}')
        return (
            f'<div id="{config["id"]}" style="{style}"></div>\n'
            f'<script>\n({_SCRIPT})({to_json(config)}, {self._payload()});\n</script>'
        )


class Image(bytes):
    """Image bytes that display themselves in a notebook, at the chart's CSS size."""

    def __new__(cls, data: bytes, format: str, width: str, height: str):
        image = super().__new__(cls, data)
        image.format = format
        image.size = {k: v for k, v in (('width', _pixels(width)), ('height', _pixels(height))) if v}
        return image

    def _repr_png_(self):
        return (bytes(self), self.size) if self.format == 'png' else None

    def _repr_jpeg_(self):
        return (bytes(self), self.size) if self.format == 'jpeg' else None

    def _repr_svg_(self):
        return self.decode() if self.format == 'svg' else None


class Video(Image):
    """Video bytes that play themselves in a notebook, looping, at the chart's CSS size."""

    def _repr_html_(self) -> str:
        source = f"data:{'video' if self.format == 'mp4' else 'image'}/{self.format};base64,{base64.b64encode(self).decode()}"
        size = ''.join(f' {name}="{value}"' for name, value in self.size.items())
        if self.format == 'mp4':
            return f'<video src="{source}"{size} autoplay loop muted playsinline controls></video>'
        return f'<img src="{source}"{size}>'


def _uses_gl(node: Any) -> bool:
    """Whether the options use an ECharts-GL component or series (``*3D``, ``*GL``, ``surface``)."""
    if isinstance(node, list):
        return any(_uses_gl(item) for item in node)
    if not isinstance(node, dict):
        return False
    return any(key in _GL_COMPONENTS
               or key == 'type' and isinstance(value, str) and (value.endswith(('3D', 'GL')) or value == 'surface')
               or key not in ('data', 'source') and _uses_gl(value)
               for key, value in node.items())


def _font_families(*sources: Any) -> list[str]:
    """The non-generic font families named in ``fontFamily`` values, in order of appearance."""
    found: dict[str, None] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == 'fontFamily' and isinstance(value, str):
                    found.update(dict.fromkeys(
                        family for part in value.split(',')
                        if (family := part.strip().strip('\'"')) and family.lower() not in _GENERIC_FONTS))
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for source in sources:
        walk(source)
    return list(found)


def _offline() -> bool:
    return os.environ.get('NOTECHARTS_OFFLINE', '') not in ('', '0')


def _choice(value: str, allowed: Any, name: str) -> str:
    if value not in get_args(allowed):
        raise ValueError(f'Invalid {name} {value!r}. Supported: {", ".join(get_args(allowed))}.')
    return value


def _css_size(value: str | int | float) -> str:
    return f'{value}px' if isinstance(value, (int, float)) else value.strip()


def _pixels(size: str) -> int | None:
    return int(float(size[:-2])) if size.endswith('px') else None
