import base64
import hashlib
import html
import os
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, get_args

from ._assets import FONT_WEIGHTS, LIBRARIES, Source, embed_fonts, font_stylesheet, library_urls
from ._codec import compress
from ._export import render_image, render_video
from ._merge import merge
from ._typos import check
from ._video import encode
from .js import to_json, to_plain
from .option import Option
from .themes import THEMES, ThemeName

if TYPE_CHECKING:
    from .widget import ChartWidget

Renderer = Literal['canvas', 'svg']
ImageFormat = Literal['png', 'jpeg', 'jpg', 'svg']
VideoFormat = Literal['gif', 'mp4', 'webp']
SaveFormat = Literal['html', ImageFormat, VideoFormat]

# One line: every chart's output carries a copy, and a notebook stores each output line as a JSON line of its own.
_SCRIPT = ' '.join(
    line for line in map(str.strip, Path(__file__).with_name('chart.js').read_text(encoding='utf-8').splitlines())
    if line and not line.startswith('//'))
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


class Image(bytes):
    """An image file's bytes, returned by Chart.to_image().

    It shows the image as a cell's last expression, at the chart's width and height.

    Write it to a file with Path("chart.png").write_bytes(image), or use Chart.save() instead.

    Attributes:
        format: "png", "jpeg" or "svg".
    """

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
    """A video file's bytes, returned by Chart.to_video().

    It plays, looping, as a cell's last expression, at the chart's width and height.

    Write it to a file with Path("chart.mp4").write_bytes(video), or use Chart.save() instead.

    Attributes:
        format: "gif", "mp4" or "webp".
    """

    def _repr_html_(self) -> str:
        source = f"data:{'video' if self.format == 'mp4' else 'image'}/{self.format};base64,{base64.b64encode(self).decode()}"
        size = ''.join(f' {name}="{value}"' for name, value in self.size.items())
        if self.format == 'mp4':
            return f'<video src="{source}"{size} autoplay loop muted playsinline controls></video>'
        return f'<img src="{source}"{size}>'


class Chart:
    """Draw an Apache ECharts chart from options written as in the ECharts docs.

    Write the options as a Python dict, exactly as the ECharts option reference
    (https://echarts.apache.org/en/option.html) and its examples write them in JavaScript. The
    chart shows itself when it is a cell's last expression; elsewhere, call display(chart). It
    resizes with its container.

    Python values can stand in for the JSON ECharts expects, anywhere in the options:

    - A pandas or polars DataFrame becomes rows of {column: value}, for dataset.source. A pandas
      index is dropped: call df.reset_index() to keep it.
    - numpy arrays, Series, Index and range become lists; a 2D array becomes a list of rows.
    - datetime, date, Timestamp and numpy datetime64 values become ISO strings, which ECharts
      reads as the viewer's local time.
    - Decimal values become floats, the only numbers JavaScript has, so digits past about the
      16th are lost.
    - NaN, inf, NaT and pd.NA become null, which ECharts draws as a gap.
    - pandas Period and Interval values become their text, such as "2025-01" or "(0, 10]".
    - GeoJSON, a GeoDataFrame or a shapely shape becomes a map, wherever ECharts expects a map
      name ("map": geojson). There is no registerMap to call.
    - JS("...") is a JavaScript function, such as a formatter.

    ECharts ignores a key it doesn't know, so a typo draws something, just not what was asked.
    A key or series type that is close to one of ECharts' own, such as itemstyle for itemStyle,
    raises an OptionWarning that names it; other unknown keys pass quietly, since they may be
    newer than notecharts or from an extension.

    Args:
        options: The ECharts options. They are copied, never modified.
        width: The chart's width: a number of pixels, or a CSS size such as "100%" or "60vh".
            Default "100%", the width of the output cell. Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. Default 500. A
            percentage needs a parent with a height, which a notebook cell doesn't have, so
            give a number.
        theme: The look: colours, fonts, axes and spacing. Options override it. One of:
            "notecharts" (default): Google Sans and quiet axes; for notebooks and apps.
            "notecharts-dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "paper", "paper-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "light", "dark": ECharts' own looks.
            Or an ECharts theme dict, such as JSON from the ECharts Theme Builder
            (https://echarts.apache.org/en/theme-builder.html).
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages:
            "canvas" (default): fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default the screen's own in the notebook,
            2 for images and 1 for videos, whose recording time grows with their pixels. A
            number applies everywhere: 3 for print, 2 for a sharp video.

    Raises:
        TypeError: options is not a dict.
        ValueError: theme or renderer is not one of the values above.

    Attributes:
        options: The options as plain JSON values (lists, strings, numbers, dicts; maps as
            GeoJSON), ready to read, edit and pass to a new Chart.
        width, height: The size as CSS, such as "600px". Set either to a number or a CSS size
            to change the chart.

    Examples:
        A bar chart, written as in the ECharts docs:

        >>> Chart({
        ...     "xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed"]},
        ...     "yAxis": {},
        ...     "series": [{"type": "bar", "data": [120, 200, 150]}],
        ... })

        A DataFrame as the dataset, with each series picking its columns by name:

        >>> week = pd.DataFrame({"day": ["Mon", "Tue", "Wed"], "sales": [120, 200, 150],
        ...                      "costs": [90, 110, 120]})
        >>> Chart({
        ...     "dataset": {"source": week},
        ...     "xAxis": {"type": "category"},
        ...     "yAxis": {},
        ...     "tooltip": {"trigger": "axis"},
        ...     "series": [{"type": "bar", "encode": {"x": "day", "y": "sales"}},
        ...                {"type": "line", "encode": {"x": "day", "y": "costs"}}],
        ... }, width=600, height=360, theme="editorial")

    See Also:
        bar, line, scatter, histogram, boxplot, heatmap, pie, radar: a chart from a DataFrame
            in one call, with options to read and adapt.
        JS: JavaScript functions, such as formatters, inside options.
        palette, gradient: colours for any colour option.
    """

    def __init__(
        self,
        options: Option | dict[str, Any],
        *,
        width: str | int = '100%',
        height: str | int = 500,
        theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                       'studio', 'light', 'dark'] | dict = 'notecharts',
        renderer: Literal['canvas', 'svg'] = 'canvas',
        pixel_ratio: float | None = None,
    ):
        self._set(options, width, height, theme, renderer, pixel_ratio)
        check(self.options)

    def _set(self, options: Any, width: Any, height: Any, theme: Any, renderer: Any, pixel_ratio: Any) -> None:
        if not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        if not isinstance(theme, dict):
            _choice(theme, ThemeName, 'theme')
        self.options = to_plain(options)
        self.width = width
        self.height = height
        self.theme = theme
        self.renderer = _choice(renderer, Renderer, 'renderer')
        self.pixel_ratio = pixel_ratio
        self._layout = None  # a template's layout step, which with_options runs again after merging

    def with_options(
        self,
        options: Option | dict[str, Any] | None = None,
        /,
        *,
        width: str | int | None = None,
        height: str | int | None = None,
        theme: Literal['notecharts', 'notecharts-dark', 'editorial', 'academic', 'paper', 'paper-dark',
                       'studio', 'light', 'dark'] | dict | None = None,
        renderer: Literal['canvas', 'svg'] | None = None,
        pixel_ratio: float | None = None,
    ) -> 'Chart':
        """Return a copy of the chart with options merged in and settings changed.

        Use it to refine a chart a template made, or to make variants of one chart, such as a
        dark one or a wide one for a slide, without building it again. The chart itself is left
        as it is, so one already shown doesn't change.

        Options merge as a template's options= does, so bar(df, options=o) and
        bar(df).with_options(o) are the same chart. A template's layout follows the merged
        options: a title added here gets the band above the plot that the chart had given up.

        Args:
            options: ECharts options merged over the chart's own. Dicts merge key by key and
                other values replace; a "series" dict applies to every series.
            width: The new width: a number of pixels, or a CSS size such as "100%". By
                default, the chart's.
            height: The new height: a number of pixels, or a CSS size. By default, the
                chart's.
            theme: The new look, a theme name or an ECharts theme dict, as for Chart(). By
                default, the chart's.
            renderer: "canvas" or "svg", as for Chart(). By default, the chart's.
            pixel_ratio: Pixels drawn per CSS pixel, as for Chart(). By default, the chart's.

        Returns:
            A new Chart.

        Raises:
            TypeError: options is not a dict.
            ValueError: theme or renderer is not one Chart() takes.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> chart.with_options({"yAxis": {"name": "USD"}, "title": {"text": "Sales"}})
            >>> chart.with_options(theme="notecharts-dark", width=1000)

        See Also:
            theme: a look adjusted for theme=.
        """
        if options is not None and not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        given = to_plain(options or {})
        merged = merge(self.options, given)
        layout = self._layout
        if layout is not None:
            merged, layout = layout(merged, given)
        chart = Chart.__new__(Chart)
        chart._set(merged, self.width if width is None else width, self.height if height is None else height,
                   self.theme if theme is None else theme, renderer or self.renderer,
                   self.pixel_ratio if pixel_ratio is None else pixel_ratio)
        check(chart.options, given)  # only what was merged in: the chart's own options were checked when made
        chart._layout = layout
        return chart

    def __setattr__(self, name: str, value: Any) -> None:  # a size set later is CSS too, wherever it is read
        super().__setattr__(name, _css_size(value) if name in ('width', 'height') else value)

    def to_html(self) -> str:
        """Return the chart as an HTML fragment, a <div> and a <script>, to put in a web page.

        The fragment loads ECharts from jsDelivr and the fonts from Google Fonts, so the page
        needs internet. With the environment variable NOTECHARTS_OFFLINE=1 it embeds them
        instead, which adds 1.5-2.5 MB. For a whole page that opens offline, use
        save("chart.html").

        Returns:
            The HTML fragment.
        """
        return self._html()

    def to_image(self, format: Literal['png', 'jpeg', 'jpg', 'svg'] = 'png') -> Image:
        """Render the chart as an image.

        The chart is drawn in a headless Chromium-based browser on this machine, with animation
        off and without the toolbox: the browser named by the environment variable
        NOTECHARTS_BROWSER, else the one install_browser() downloaded, else Chrome, Edge,
        Brave, Chromium or another installed one. The first export starts the browser and
        caches ECharts and the fonts; later ones take under a second, offline too.

        An image is width x height times pixel_ratio, which is 2 unless set: a 600 x 360
        chart gives a 1200 x 720 PNG. Give width and height in pixels.

        Args:
            format: The image format:
                "png" (default): for notebooks, documents, slides and the web.
                "jpeg" or "jpg": smaller for busy images, but text gets fuzzy edges.
                "svg": vector, for papers and print; it scales without blurring, its text
                    stays selectable, and it carries the fonts its text uses.

        Returns:
            The image file's bytes, which show the image as a cell's last expression.

        Raises:
            RuntimeError: no browser could start (call install_browser(), or set
                NOTECHARTS_BROWSER), or the chart failed to render; the message has the
                JavaScript error.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150], width=600, height=360)
            >>> chart.to_image()
            >>> chart.to_image("svg")

        See Also:
            save: write an image, a video or a page to a file.
        """
        format = 'jpeg' if _choice(format, ImageFormat, 'format') == 'jpg' else format
        config, payload = self._arguments(export=format)
        image = render_image(_PAGE.format(self._fragment(config, payload)))
        # An SVG names its fonts, which the page loaded, so it carries them to where they aren't installed.
        if format == 'svg' and config['fonts']:
            image = embed_fonts(image, config['fonts']['families'])
        return Image(image, format, self.width, self.height)

    def to_video(self, format: Literal['gif', 'mp4', 'webp'] = 'gif', *, fps: float = 25,
                 duration: float | None = None) -> Video:
        """Record the chart's animation as a video.

        It records what ECharts animates: the chart's entry, and a timeline playing through
        its periods once. Set the motion in the options, as in ECharts: animationDuration,
        animationEasing, animationDelay and timeline.playInterval. Frames are drawn in the
        same headless browser as images, on a clock notecharts steps, so a video comes out the
        same on every run and machine; a slow machine only takes longer.

        A video is width x height times pixel_ratio, which is 1 unless set. Give width and
        height in pixels, and pixel_ratio=2 for slides, at about twice the recording time.

        Encoding needs ffmpeg: the first with the format's encoder, on PATH (Colab, conda and
        most Linux images have one) or installed by pip install "notecharts[video]".

        Args:
            format: The video format:
                "gif" (default): plays wherever images do, such as READMEs, chat and email;
                    256 colours a frame, so gradients and glows band.
                "mp4": the smallest by far, for slides, social posts and pages.
                "webp": lossless and smaller than a GIF, for the web and GitHub; not every
                    app plays it.
            fps: Frames per second.
            duration: Seconds to record. By default, until nothing moves and a playing
                timeline has reached its last period, then one second more, so the finished
                chart can be read before a GIF loops. Endless motion, such as effectScatter
                ripples or ECharts-GL's autoRotate, needs it.

        Returns:
            The video file's bytes, which play as a cell's last expression.

        Raises:
            ValueError: fps or duration is not positive.
            RuntimeError: no ffmpeg with the format's encoder was found (the message lists
                each one tried), no browser could start, the chart failed to render, or it
                was still animating after 60 seconds without a duration.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150], width=600, height=360)
            >>> chart.to_video("mp4", duration=2)

        See Also:
            save: write the video to a file.
        """
        format = _choice(format, VideoFormat, 'format')
        if fps <= 0 or duration is not None and duration <= 0:
            raise ValueError('fps and duration must be positive.')
        page = _PAGE.format(self._html(export='video'))
        data = encode(format, fps, lambda: render_video(page, fps, duration))
        return Video(data, format, self.width, self.height)

    def save(self, path: str | os.PathLike,
             format: Literal['png', 'jpeg', 'jpg', 'svg', 'gif', 'mp4', 'webp', 'html'] | None = None, *,
             fps: float = 25, duration: float | None = None) -> None:
        """Write the chart to a file: an image, a video, or a web page that opens offline.

        Images and videos are made as by to_image() and to_video(). A page embeds ECharts and
        the fonts (1.5-2.5 MB), so it opens in any browser without internet.

        Args:
            path: The file to write.
            format: The file format. By default, path's suffix: ".png", ".jpeg" or ".jpg",
                ".svg", ".gif", ".mp4", ".webp" or ".html".
            fps: Frames per second.
            duration: Seconds to record. By default, until nothing moves and a playing
                timeline has reached its last period, then one second more, so the finished
                chart can be read before a GIF loops. Endless motion, such as effectScatter
                ripples or ECharts-GL's autoRotate, needs it.

        Raises:
            ValueError: the format is not one of those above, or path has no suffix to tell it
                from.
            RuntimeError: as for to_image() and to_video().

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150], width=600, height=360)
            >>> chart.save("sales.png")
            >>> chart.save("sales.html")
            >>> chart.save("figure", format="svg")
        """
        format = format or Path(path).suffix.lstrip('.').lower()
        if not format:
            raise ValueError(f"Can't tell the format from {str(path)!r}: add a suffix, such as .png, or pass format=.")
        _choice(format, SaveFormat, 'format')
        if format == 'html':
            data = _PAGE.format(self._html(source='inline')).encode()
        elif format in get_args(VideoFormat):
            data = self.to_video(format, fps=fps, duration=duration)
        else:
            data = self.to_image(format)
        Path(path).write_bytes(data)

    def _repr_html_(self) -> str:
        return self.to_html()

    def widget(self) -> 'ChartWidget':
        """Return the chart as a live widget, which Python can redraw and read clicks from.

        Show the widget as a cell's last expression, then call its update() with new options
        or a new Chart: ECharts animates from what is shown to them. Its clicked attribute
        holds the last item clicked. A widget is drawn by the running kernel, so a notebook
        reopened without running it, or exported to HTML, shows no chart there; for a chart
        that stays, redraw an ordinary one with IPython's display(chart, display_id=True).

        Needs pip install "notecharts[widget]".

        Returns:
            ChartWidget: the live chart.

        Raises:
            ImportError: anywidget isn't installed.

        Examples:
            >>> w = line(x=[1, 2, 3], y=[3, 1, 2]).widget()
            >>> w.update(bar(x=["a", "b", "c"], y=[3, 1, 2]))
            >>> w.clicked
        """
        from .widget import ChartWidget
        return ChartWidget(self)

    def _arguments(self, export: str | None = None, source: Source | None = None) -> tuple[dict[str, Any], str]:
        """The config and the payload that chart.js's function takes."""
        maps: dict[str, Any] = {}
        options = _lift_maps(self.options, maps)  # first, so that no map's own contents count as options
        source = source or ('cache' if export else 'inline' if _offline() else 'cdn')
        theme = THEMES[self.theme] if isinstance(self.theme, str) else to_plain(self.theme)
        families = _font_families(options, theme)
        names = [name for name in LIBRARIES if name != 'echarts-gl' or _uses_gl(options)]
        config = {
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
        return config, compress({'options': options, 'maps': maps})

    def _html(self, export: str | None = None, source: Source | None = None) -> str:
        return self._fragment(*self._arguments(export, source))

    def _fragment(self, config: dict[str, Any], payload: str) -> str:
        style = html.escape(f'width:{self.width};height:{self.height}')
        return (
            f'<div id="{config["id"]}" style="{style}"></div>'
            f'<script>({_SCRIPT})({to_json(config)},{payload});</script>'
        )


def _lift_maps(node: Any, maps: dict[str, Any]) -> Any:
    """A copy of *node* with each GeoJSON value moved into *maps* and replaced by its name there, as
    ECharts expects. ``data`` and ``source`` hold data, not options, so they are left as they are."""
    if isinstance(node, list):
        return [_lift_maps(item, maps) if isinstance(item, (dict, list)) else item for item in node]
    if isinstance(node.get('type'), str) and node['type'] in _GEOJSON_TYPES:
        name = 'geojson-' + hashlib.sha1(to_json(node).encode()).hexdigest()[:12]
        maps[name] = node
        return name
    return {key: _lift_maps(value, maps) if isinstance(value, (dict, list)) and key not in ('data', 'source')
            else value for key, value in node.items()}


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
