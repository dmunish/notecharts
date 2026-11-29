import html
import os
import urllib.parse
import uuid
from pathlib import Path
from typing import Literal, get_args

from IPython.display import HTML, Image, display

from ._codec import compress, extract_columnar
from ._export import render_to_bytes
from ._fonts import discover_fonts
from ._serialize import JSCode, contains_jscode, serialize_options, to_json, to_plain
from .option import Option

__all__ = ['Chart', 'JSCode', 'Renderer', 'Theme']

Renderer = Literal['canvas', 'svg']
Theme = Literal['light', 'dark']
Format = Literal['html', 'png', 'jpeg', 'svg']
DisplayMode = Literal['interactive', 'static']

_HTML_TEMPLATE_FILE = Path(__file__).parent / 'chart.html'
with open(_HTML_TEMPLATE_FILE, encoding='utf-8') as _f:
    _HTML_TEMPLATE = _f.read()


def _validate_param(value: str, allowed: type, name: str) -> str:
    norm = value.strip().lower()
    if norm not in get_args(allowed):
        raise ValueError(
            f'Invalid {name} {norm!r}. Supported: {", ".join(get_args(allowed))}.'
        )
    return norm


class Chart:

    def __init__(
        self,
        options: Option,
        width: str | int = '99%',
        height: str | int = '500px',
        renderer: Literal['canvas', 'svg'] = 'canvas',
        theme: Literal['light', 'dark'] = 'light',
        devicePixelRatio: float = 1,
        maps: dict | None = None,
        compress: bool = True,
    ):
        """
        Render an Apache ECharts figure in a Jupyter notebook.

        Google Fonts are auto-loaded for any ``fontFamily`` value found inside
        *options*.  GeoJSON maps can be registered via the *maps* parameter.

        Args:
            options: The ECharts option dictionary.
            width: CSS width of the chart container; numbers are pixels.  Default ``"99%"``.
            height: CSS height of the chart container; numbers are pixels.  Default ``"500px"``.
            renderer: ``"canvas"`` (default) or ``"svg"``.
            theme: ``"light"`` (default) or ``"dark"``.
            devicePixelRatio: Pixel ratio for canvas rendering.  Default ``1``.
            maps: Map name → GeoJSON data.  Default ``None``.
            compress: Compress the option payload.  Default ``True``.

        Raises:
            TypeError: *options* is not a dict, or *maps* is not dict/None.
            ValueError: *renderer* or *theme* has an invalid value.
        """
        if not isinstance(options, dict):
            raise TypeError(
                f'Chart options must be a dictionary, got {type(options).__name__}.'
            )
        if maps is not None and not isinstance(maps, dict):
            raise TypeError(
                f'Chart maps must be a dictionary or None, got {type(maps).__name__}.'
            )

        self.renderer = _validate_param(renderer, Renderer, 'renderer')
        self.theme = _validate_param(theme, Theme, 'theme')
        self.devicePixelRatio = devicePixelRatio
        self.options = to_plain(options)
        self.maps = to_plain(maps or {})
        self.width = _css_size(width)
        self.height = _css_size(height)
        self.compress = compress

        if self.theme == 'light':
            self.options.setdefault('backgroundColor', 'white')
        self.fonts = list(discover_fonts(self.options, JSCode))

    def _make_chart_html(self, chart_id: str | None = None) -> str:
        if chart_id is None:
            chart_id = f'echart_{uuid.uuid4().hex}'

        if self.compress:
            skeleton, blob = extract_columnar(self.options)
            options_code = compress(serialize_options(skeleton), blob)
            maps_code = compress(to_json(self.maps))
        else:
            options_code = serialize_options(self.options)
            maps_code = to_json(self.maps)

        return (_HTML_TEMPLATE
            .replace('__FONT_LINK__', self._build_font_link())
            .replace('__CHART_ID__', chart_id)
            .replace('__WIDTH__', html.escape(self.width))
            .replace('__HEIGHT__', html.escape(self.height))
            .replace('__THEME__', self.theme)
            .replace('__RENDERER__', self.renderer)
            .replace('__DEVICE_PIXEL_RATIO__', str(self.devicePixelRatio))
            .replace('__COMPRESS_FORMAT__', 'zstd' if self.compress else 'none')
            .replace('__HAS_MAPS__', _bool_js(self.maps))
            .replace('__MAPS_COMPRESSED__', _bool_js(self.compress))
            .replace('__HAS_FONTS__', _bool_js(self.fonts))
            # Payloads last, so their content is never scanned for placeholders.
            .replace('__MAPS_DATA__', maps_code)
            .replace('__OPTIONS_DATA__', options_code)
        )

    def _build_font_link(self) -> str:
        if not self.fonts:
            return ''
        base = 'https://fonts.googleapis.com/css2'
        params = {'family': self.fonts, 'display': 'swap'}
        qs = urllib.parse.urlencode(params, doseq=True)
        return f'<link href="{base}?{qs}" rel="stylesheet">'

    def save(
        self,
        format: Literal['html', 'png', 'jpeg', 'svg'] | None = None,
        path: str | os.PathLike | None = None,
    ) -> bytes | None:
        """
        Export the chart to raw bytes, or to a file when *path* is given.

        Args:
            format: ``"html"``, ``"png"``, ``"jpeg"``, or ``"svg"``.  Defaults to
                ``"png"``, or is inferred from the *path* suffix when provided.
                Raster and vector formats are rendered by the remote renderer.
            path: Optional destination file path.  When given, the bytes are
                written there and *None* is returned.

        Returns:
            The chart payload in the requested format, or *None* when *path*
            is given.

        Raises:
            ValueError: *format* is unsupported, or *options* contain ``JSCode``
                when a non-HTML format is requested.
        """
        if format is None:
            format = Path(path).suffix.lstrip('.').lower() if path else 'png'
        format = _validate_param(format, Format, 'format')

        if format == 'html':
            payload = self._make_chart_html().encode('utf-8')
        else:
            if contains_jscode(self.options):
                raise ValueError(
                    'JSCode options can only be exported as HTML. '
                    'Use save(format="html").'
                )
            payload = render_to_bytes(
                options=self.options,
                maps=self.maps,
                width=self.width,
                height=self.height,
                theme=self.theme,
                device_pixel_ratio=self.devicePixelRatio,
                format=format,
            )

        if path is None:
            return payload
        Path(path).write_bytes(payload)
        return None

    def display(
        self,
        mode: Literal['interactive', 'static'] = 'interactive',
    ) -> None:
        """
        Render the chart in the notebook.

        Args:
            mode: ``"interactive"`` (default) embeds the live ECharts HTML;
                ``"static"`` renders a remote PNG and embeds it as an image.

        Raises:
            ValueError: *mode* is invalid, or *options* contain ``JSCode``
                when ``mode="static"`` is requested.
        """
        if _validate_param(mode, DisplayMode, 'mode') == 'static':
            display(
                Image(
                    data=self.save(format='png'),
                    format='png',
                    width=self._css_pixel(self.width),
                    height=self._css_pixel(self.height),
                )
            )
        else:
            display(HTML(self._make_chart_html()))

    @staticmethod
    def _css_pixel(value: str) -> int | None:
        if value.endswith('px'):
            return int(float(value[:-2]))
        return None

    def _repr_html_(self) -> str:
        return self._make_chart_html()


def _bool_js(value) -> str:
    return 'true' if value else 'false'


def _css_size(value: str | int | float) -> str:
    return f'{value}px' if isinstance(value, (int, float)) else value.strip()