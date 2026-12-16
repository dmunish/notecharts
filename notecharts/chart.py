import base64
import hashlib
import json
import os
import uuid
from collections import Counter
import dataclasses
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Literal, get_args

from ._assets import FONT_WEIGHTS, LIBRARIES, Source, embed_fonts, font_stylesheet, library_urls
from ._code import _ROWS, Code
from ._code import source as _source
from ._codec import compress
from ._export import render_image, render_video
from ._html import fragment as _fragment
from ._html import page as _page
from ._merge import merge
from ._typos import check
from ._video import encode
from .js import DATA_KEYS, to_json, to_plain
from .option import Option
from .themes import THEMES, ThemeName

if TYPE_CHECKING:
    from .widget import ChartWidget

Renderer = Literal['canvas', 'svg']
ImageFormat = Literal['png', 'jpeg', 'jpg', 'svg']
VideoFormat = Literal['gif', 'mp4', 'webp']
SaveFormat = Literal['html', ImageFormat, VideoFormat]

_GENERIC_FONTS = {'serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui', 'ui-serif',
                  'ui-sans-serif', 'ui-monospace', 'ui-rounded', 'math', 'emoji', 'fangsong',
                  'inherit', 'initial', 'unset'}
_PIXEL_RATIOS = {None: None, 'video': 1}  # None: ECharts takes the screen's
_GL_COMPONENTS = {'globe', 'geo3D', 'mapbox3D', 'grid3D'}
_GEOJSON_TYPES = {'FeatureCollection', 'Feature', 'GeometryCollection', 'Point', 'MultiPoint',
                  'LineString', 'MultiLineString', 'Polygon', 'MultiPolygon'}


def _choice(value: str, allowed: Any, name: str) -> str:
    if value not in get_args(allowed):
        raise ValueError(f'Invalid {name} {value!r}. Supported: {", ".join(get_args(allowed))}.')
    return value


@dataclass(frozen=True)
class Settings:
    """The size and look a chart is drawn with. Sizes are CSS, however they were given."""
    width: str | int = 700
    height: str | int = 500
    theme: ThemeName | dict = 'light'
    renderer: Renderer = 'canvas'
    pixel_ratio: float | Literal['auto'] = 'auto'

    def __post_init__(self) -> None:
        if not isinstance(self.theme, dict):
            _choice(self.theme, ThemeName, 'theme')
        _choice(self.renderer, Renderer, 'renderer')
        ratio = self.pixel_ratio
        if not (ratio == 'auto' or isinstance(ratio, (int, float)) and not isinstance(ratio, bool) and ratio > 0):
            raise ValueError(f'Invalid pixel_ratio {ratio!r}. Supported: "auto" or a positive number.')
        for name in ('width', 'height'):
            size = getattr(self, name)
            object.__setattr__(self, name, f'{size}px' if isinstance(size, (int, float)) else size.strip())

    def replace(self, **given: Any) -> 'Settings':
        """A copy with the settings in *given* that aren't None."""
        return dataclasses.replace(self, **{name: value for name, value in given.items() if value is not None})


BUILT_IN = Settings()
_defaults = BUILT_IN


def defaults() -> Settings:
    """The settings charts take when they give none of their own: set_defaults()'s, else the built-in."""
    return _defaults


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

    A chart never changes once made: with_options(width=600) returns a copy with another size,
    look or options, and assigning to an attribute raises AttributeError.

    Args:
        options: The ECharts options. They are copied, never modified.
        width: The chart's width: a number of pixels, or a CSS size such as "100%", which
            fills the output cell or the page. By default 700, or what set_defaults() set.
            Images and videos need a number.
        height: The chart's height: a number of pixels, or a CSS size. By default 500, or
            what set_defaults() set. A percentage needs a parent with a height, which a
            notebook cell doesn't have, so give a number.
        theme: The look: colours, fonts, axes and spacing. Options override it. By default
            "light", or the one set_defaults() set. One of:
            "light": Google Sans and quiet axes; for notebooks and apps.
            "dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "ink", "ink-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "echarts", "echarts-dark": ECharts' own looks.
            Or an ECharts theme dict: a look adjusted by theme(), or JSON from the ECharts
            Theme Builder (https://echarts.apache.org/en/theme-builder.html).
        renderer: How the chart is drawn in the notebook, in to_html() and in saved pages. By
            default "canvas", or what set_defaults() set:
            "canvas": fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
            Exports choose for themselves: SVG files are drawn as SVG, everything else on a
            canvas.
        pixel_ratio: Pixels drawn per CSS pixel. By default "auto", or what set_defaults()
            set:
            "auto": the screen's own in the notebook, 2 for images and 1 for videos, whose
                recording time grows with their pixels.
            A number applies everywhere: 3 for print, 2 for a sharp video.

    Raises:
        TypeError: options is not a dict.
        ValueError: theme, renderer or pixel_ratio is not one of the values above.

    Attributes:
        options: The options as plain JSON values (lists, strings, numbers, dicts; maps as
            GeoJSON), ready to read, edit and pass to a new Chart.
        width, height: The size as CSS, such as "600px".
        theme, renderer, pixel_ratio: The settings the chart was made with, or took from
            set_defaults().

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
        width: str | int | None = None,
        height: str | int | None = None,
        theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                       'echarts', 'echarts-dark'] | dict | None = None,
        renderer: Literal['canvas', 'svg'] | None = None,
        pixel_ratio: float | Literal['auto'] | None = None,
    ):
        if not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        self._set(to_plain(options), {}, defaults().replace(width=width, height=height, theme=theme, renderer=renderer,
                                                            pixel_ratio=pixel_ratio), None)
        check(self.options)

    def _set(self, base: dict, given: dict, settings: Settings, layout: Callable[[dict, dict], dict] | None) -> None:
        """A chart is layers: what a template built (*base*), what the user merged into it (*given*), and
        a template's *layout* step, which fits the merged options and *given*. They are kept so that
        with_options() can add to *given* and lay out again."""
        self._base, self._given, self._settings, self._layout = base, given, settings, layout
        merged = merge(base, given)
        self._options = layout(merged, given) if layout else merged

    @classmethod
    def _layered(cls, base: dict, given: dict, settings: Settings, layout: Callable[[dict, dict], dict] | None) -> 'Chart':
        chart = cls.__new__(cls)
        chart._set(to_plain(base), to_plain(given), settings, layout)
        return chart

    @property
    def options(self) -> dict:
        return self._options

    @property
    def settings(self) -> Settings:
        return self._settings

    width = property(lambda self: self._settings.width)
    height = property(lambda self: self._settings.height)
    theme = property(lambda self: self._settings.theme)
    renderer = property(lambda self: self._settings.renderer)
    pixel_ratio = property(lambda self: self._settings.pixel_ratio)

    def with_options(
        self,
        options: Option | dict[str, Any] | None = None,
        /,
        *,
        width: str | int | None = None,
        height: str | int | None = None,
        theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                       'echarts', 'echarts-dark'] | dict | None = None,
        renderer: Literal['canvas', 'svg'] | None = None,
        pixel_ratio: float | Literal['auto'] | None = None,
    ) -> 'Chart':
        """Return a copy of the chart with more options merged in, or a new size or look.

        Use it to refine a chart a template made, with ECharts options the template's keywords
        don't cover, or to make variants of one chart without building it again: a dark one,
        a wide one for a slide, an SVG one for print. The chart itself is left as it is, so one
        already shown in a cell doesn't change.

        Options merge exactly as a template's options= does, so bar(df, options=o) and
        bar(df).with_options(o) are the same chart. A template's layout follows the merged
        options: a title added here gets back the band above the plot that a chart without
        one gives up.

        Args:
            options: ECharts options merged over the chart's own, for anything else to change:
                {"yAxis": {"name": "USD"}}. Dicts merge key by key and other values replace;
                a "series" dict applies to every series. By default, none.
            width: The new width: a number of pixels, or a CSS size such as "100%". By
                default, the chart's own.
            height: The new height: a number of pixels, or a CSS size. By default, the
                chart's own.
            theme: The new look, by name or as an ECharts theme dict, such as one from
                theme(). By default, the chart's own. The names:
                "light": Google Sans and quiet axes; for notebooks and apps.
                "dark": the same on a dark background.
                "editorial": a serif title over a sans body; for articles and reports.
                "academic": STIX Two Text, outlined bars, no animation; for papers and print.
                "ink", "ink-dark": Oswald and greys; for slides, up to three series.
                "studio": Bricolage Grotesque on a dark surface; for social posts.
                "echarts", "echarts-dark": ECharts' own looks.
            renderer: How the chart is drawn in the notebook and in saved pages. By default,
                the chart's own:
                "canvas": fastest, and the one for large data.
                "svg": vector shapes, so text stays crisp when zoomed or printed.
            pixel_ratio: Pixels drawn per CSS pixel. By default, the chart's own:
                "auto": the screen's own in the notebook, 2 for images and 1 for videos.
                A number applies everywhere: 3 for print, 2 for a sharp video.

        Returns:
            A new Chart, which shows itself as a cell's last expression.

        Raises:
            TypeError: options is not a dict.
            ValueError: theme, renderer or pixel_ratio is not one of the values above.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> chart.with_options({"title": {"text": "Sales"}, "yAxis": {"name": "USD"}})

            Labels on every bar, through a "series" dict:

            >>> chart.with_options({"series": {"label": {"show": True, "position": "top"}}})

            Variants of the same chart, for a dark slide and for print:

            >>> chart.with_options(theme="dark", width=1000, height=500)
            >>> chart.with_options(renderer="svg", pixel_ratio=3)

        See Also:
            theme: a look with its font, colours or keys changed, for theme=.
            set_defaults: the size and look of every chart after it, not one.
            Chart: a chart from ECharts options written in full.
        """
        if options is not None and not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        added = to_plain(options or {})
        chart = Chart._layered(self._base, merge(self._given, added), self._settings.replace(
            width=width, height=height, theme=theme, renderer=renderer, pixel_ratio=pixel_ratio), self._layout)
        check(chart.options, added)  # only what was merged in: the chart's own options were checked when made
        return chart

    def to_html(self, *, page: bool = False, inline: bool | None = None) -> str:
        """Return the chart as HTML: a fragment to put in a web page, or a whole page.

        Use a fragment to put the chart in a page of your own, such as a Flask or Dash
        template or a static site, and a whole page to serve or send the chart on its own.
        save("chart.html") writes the whole page, built in, to a file.

        Args:
            page: What to return:
                False (default): a fragment, a <div> and a <script>, for a page of your own.
                True: a whole HTML document, which opens in any browser.
            inline: Where ECharts and the fonts come from. By default, built in for a whole
                page, and from the internet for a fragment, unless the environment variable
                NOTECHARTS_OFFLINE=1 is set:
                False: loaded from jsDelivr and Google Fonts, so the page needs internet,
                    and the HTML stays a few kilobytes plus the data.
                True: built into the HTML, which adds 1.5-2.5 MB, so it opens without
                    internet.

        Returns:
            The HTML, as a string.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> fragment = chart.to_html()

            A small page for a website, which loads ECharts from the internet:

            >>> page = chart.to_html(page=True, inline=False)

        See Also:
            save: write the page, or an image or a video, to a file.
            widget: a chart Python can redraw and read clicks from, in a notebook.
        """
        inline = (page or _offline()) if inline is None else inline
        fragment = self._html(source='inline' if inline else 'cdn')
        return _page(fragment) if page else fragment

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
        config, payload = self.bundle(export=format)
        image = render_image(_page(_fragment(config, payload, self.width, self.height)))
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
            fps: Frames per second. By default 25, smooth for a chart's motion; more takes
                longer to record, and fewer makes a smaller GIF.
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
        recording = _page(self._html(export='video'))
        data = encode(format, fps, lambda: render_video(recording, fps, duration))
        return Video(data, format, self.width, self.height)

    def save(self, path: str | os.PathLike,
             format: Literal['png', 'jpeg', 'jpg', 'svg', 'gif', 'mp4', 'webp', 'html'] | None = None, *,
             fps: float | None = None, duration: float | None = None) -> None:
        """Write the chart to a file: an image, a video, or a web page that opens offline.

        Images and videos are made as by to_image() and to_video(), and a page is
        to_html(page=True): it builds ECharts and the fonts in (1.5-2.5 MB), so it opens in any
        browser without internet.

        Args:
            path: The file to write.
            format: The file format. By default, path's suffix: ".png", ".jpeg" or ".jpg",
                ".svg", ".gif", ".mp4", ".webp" or ".html".
            fps: Frames per second. By default 25, smooth for a chart's motion; more takes
                longer to record, and fewer makes a smaller GIF.
            duration: Seconds to record. By default, until nothing moves and a playing
                timeline has reached its last period, then one second more, so the finished
                chart can be read before a GIF loops. Endless motion, such as effectScatter
                ripples or ECharts-GL's autoRotate, needs it.

        Raises:
            ValueError: the format is not one of those above, or path has no suffix to tell it
                from.
            TypeError: fps or duration is given for a format that isn't a video.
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
        video = {name: value for name, value in (('fps', fps), ('duration', duration)) if value is not None}
        if video and format not in get_args(VideoFormat):
            raise TypeError(f"{' and '.join(video)} only apply to videos, not to {format!r}.")
        if format == 'html':
            data = self.to_html(page=True).encode()
        elif format in get_args(VideoFormat):
            data = self.to_video(format, **video)
        else:
            data = self.to_image(format)
        Path(path).write_bytes(data)

    def to_python(self, *, data: bool = False) -> Code:
        """Return the code that draws this chart with Chart(), to read, copy and edit.

        Use it to see the ECharts options a template built, and to go on from them when
        options= or with_options() aren't enough: the code is a plain Chart() call with every
        option written out, so nothing is hidden and nothing needs the template any more.
        Settings that differ from the built-in defaults are written too, so the code draws the
        same chart in any notebook.

        Args:
            data: Write every row of each table. By default a table longer than a few rows
                shows its first rows and says how many more there are, so the options stay
                readable; that code draws only the rows shown.

        Returns:
            The Python code, a string that shows as highlighted code as a cell's last
            expression.

        Examples:
            >>> bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150]).to_python()

            Every row, ready to save as a script:

            >>> code = line(x=list(range(10)), y=list(range(10))).to_python(data=True)

        See Also:
            to_js: the same chart as JavaScript, for a web page.
            from_js: Python code from an ECharts example in JavaScript.
        """
        settings = []
        for field in dataclasses.fields(Settings):
            value = getattr(self, field.name)
            if value != getattr(BUILT_IN, field.name):
                value = int(_pixels(value)) if field.name in ('width', 'height') and _pixels(value) is not None else value
                settings.append(f'{field.name}={_source(value, True, 4)}')
        options = _source(self.options, True, 0, rows=None if data else _ROWS)
        return Code('import notecharts as nc\n\nnc.Chart(' + ', '.join([options, *settings]) + ')', 'python')

    def to_js(self) -> Code:
        """Return the chart as JavaScript for ECharts itself, to put in a web page.

        Use it to hand a chart made in a notebook to a web app or a front-end team: the code
        draws the same chart with ECharts alone, without notecharts. It registers the chart's
        theme and maps, as ECharts needs, and names the fonts the page must load and the size
        the chart's element needs. Every row of data is written.

        Returns:
            The JavaScript code, a string that shows as highlighted code as a cell's last
            expression.

        Examples:
            >>> bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150]).to_js()

        See Also:
            to_python: the same chart as Python code.
            to_html: the chart as HTML, which loads ECharts by itself.
        """
        theme = THEMES[self.theme] if isinstance(self.theme, str) else self.theme
        name = {'echarts': None, 'echarts-dark': 'dark'}.get(self.theme, 'notecharts') if isinstance(self.theme, str) else 'notecharts'
        found = scan(self.options, theme)
        options, maps, families = found.options, found.maps, found.fonts
        lines = [f'// ECharts {LIBRARIES["echarts"].split("@")[1].split("/")[0]}.'
                 f' The element needs a size: {self.width} wide, {self.height} high.']
        if families:
            lines.append(f'// Fonts to load, such as from Google Fonts: {", ".join(families)}.')
        lines += [f'echarts.registerMap({json.dumps(n)}, {_source(m, False)});' for n, m in maps.items()]
        if name == 'notecharts':
            lines.append(f'echarts.registerTheme("notecharts", {_source(theme, False)});')
        lines += [f'const chart = echarts.init(document.getElementById("chart"), {json.dumps(name)},'
                  f' {{renderer: {json.dumps(self.renderer)}}});',
                  f'chart.setOption({_source(options, False)});']
        return Code('\n'.join(lines), 'javascript')

    def _repr_html_(self) -> str:
        return self.to_html()

    def __repr__(self) -> str:
        series = self.options.get('series', self.options.get('baseOption', {}).get('series', []))
        kinds = Counter(s.get('type', '?') for s in (series if isinstance(series, list) else [series])
                        if isinstance(s, dict))
        drawn = ', '.join(kind + (f'×{n}' if n > 1 else '') for kind, n in kinds.items()) or 'no series'
        size = '×'.join(size.removesuffix('px') for size in (self.width, self.height))
        theme = repr(self.theme) if isinstance(self.theme, str) else 'custom'
        return f'<Chart {drawn} · {size} · theme {theme}>'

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

    def bundle(
        self,
        export: Literal['png', 'jpeg', 'svg', 'video'] | None = None,
        source: Literal['cdn', 'cache', 'inline'] | None = None,
    ) -> tuple[dict[str, Any], str]:
        """Return what a browser needs to draw the chart: the arguments of chart.js's one function.

        Every way a chart leaves Python, an HTML fragment, an image, a video or a widget, is
        made from this pair, so it shows exactly what the browser receives. Most charts never
        need it; use it to build your own output, such as a page that draws charts with its
        own script, or to see what a chart weighs.

        Args:
            export: What the chart is drawn for. By default, a notebook or a web page:
                "png", "jpeg": a raster image, drawn on a canvas.
                "svg": an SVG image, drawn as SVG.
                "video": frames the page steps through on a clock of its own.
            source: Where the browser gets ECharts and the fonts. By default the internet
                (jsDelivr and Google Fonts), the copies cached on this machine for an export,
                or copies built in when NOTECHARTS_OFFLINE=1 is set:
                "cdn": loaded from the internet.
                "cache": the cached copies, read from disk by the export browser.
                "inline": built into the config as data: URLs, so no internet is needed.

        Returns:
            A pair: the config, a dict of the element id, the library URLs, the theme, the
            fonts, the renderer, the pixel ratio and the export; and the payload, the options
            and the maps lifted out of them, compressed into a JavaScript string literal.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> config, payload = chart.bundle()
            >>> list(config["libraries"])
            ['echarts']

        See Also:
            to_html: the same pair, as an HTML fragment or a page.
            widget: the same pair, sent to a live widget.
        """
        source = source or ('cache' if export else 'inline' if _offline() else 'cdn')
        theme = THEMES[self.theme] if isinstance(self.theme, str) else to_plain(self.theme)
        found = scan(self.options, theme)
        families = found.fonts
        names = [name for name in LIBRARIES if name != 'echarts-gl' or found.uses_gl]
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
            'devicePixelRatio': _PIXEL_RATIOS.get(export, 2) if self.pixel_ratio == 'auto' else self.pixel_ratio,
            'export': export,
        }
        return config, compress({'options': found.options, 'maps': found.maps})

    def _html(self, export: str | None = None, source: Source | None = None) -> str:
        return _fragment(*self.bundle(export, source), self.width, self.height)


@dataclass
class Scan:
    """What the browser needs to know about a chart, found in one pass over its options."""
    options: Any  # a copy with each GeoJSON value replaced by its name in maps
    maps: dict[str, Any]
    fonts: list[str]  # the non-generic families named by fontFamily, in order of appearance
    uses_gl: bool  # an ECharts-GL component or series (``*3D``, ``*GL``, ``surface``)


def scan(options: Any, theme: Any = None) -> Scan:
    """Walk *options* once, and *theme* for its fonts. Inside ``data`` and ``source``, which hold data, not
    options, and in the theme, no map or GL component is looked for, but a font (an item's own label)
    still counts. Maps are lifted as the walk meets them and not entered, so a feature's own ``type`` or
    ``fontFamily`` property doesn't count as an option."""
    maps: dict[str, Any] = {}
    fonts: dict[str, None] = {}
    uses_gl = False

    def walk(node: Any, inert: bool) -> Any:
        nonlocal uses_gl
        if isinstance(node, list):
            return [walk(item, inert) if isinstance(item, (dict, list)) else item for item in node]
        if not inert and isinstance(node.get('type'), str) and node['type'] in _GEOJSON_TYPES:
            name = 'geojson-' + hashlib.sha1(to_json(node).encode()).hexdigest()[:12]
            maps[name] = node
            return name
        copy = {}
        for key, value in node.items():
            if key == 'fontFamily' and isinstance(value, str):
                fonts.update(dict.fromkeys(
                    family for part in value.split(',')
                    if (family := part.strip().strip('\'"')) and family.lower() not in _GENERIC_FONTS))
            elif not inert and (key in _GL_COMPONENTS or key == 'type' and isinstance(value, str)
                                and (value.endswith(('3D', 'GL')) or value == 'surface')):
                uses_gl = True
            copy[key] = walk(value, inert or key in DATA_KEYS) if isinstance(value, (dict, list)) else value
        return copy

    lifted = walk(options, False)
    if isinstance(theme, dict):
        walk(theme, True)
    return Scan(lifted, maps, list(fonts), uses_gl)


def set_defaults(
    *,
    width: str | int | None = None,
    height: str | int | None = None,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    renderer: Literal['canvas', 'svg'] | None = None,
    pixel_ratio: float | Literal['auto'] | None = None,
) -> None:
    """Set the size and look that every chart made after it takes, unless it gives its own.

    Use it once at the top of a notebook instead of on every call: theme="academic" and a
    fixed size for a paper, width="100%" for charts that fill an app's page. It applies to
    Chart() and every template, and a chart's own argument still wins. Charts already made
    keep what they were made with.

    Only appearance can be set this way, never what a chart says, such as its bins or axis
    types, so a cell draws the same data the same way in any notebook.

    Each call changes only the settings it gives. Called with none, it restores the built-in
    defaults.

    Args:
        width: The width of charts: a number of pixels, or a CSS size such as "100%", which
            fills the output cell or the page. Built in: 700, which suits a notebook. Images
            and videos need a number.
        height: The height of charts: a number of pixels, or a CSS size. Built in: 500.
        theme: The look, by name or as an ECharts theme dict, such as one from theme().
            Built in: "light". The names:
            "light": Google Sans and quiet axes; for notebooks and apps.
            "dark": the same on a dark background.
            "editorial": a serif title over a sans body; for articles and reports.
            "academic": STIX Two Text, outlined bars, no animation; for papers and print.
            "ink", "ink-dark": Oswald and greys; for slides, up to three series.
            "studio": Bricolage Grotesque on a dark surface; for social posts.
            "echarts", "echarts-dark": ECharts' own looks.
        renderer: How charts are drawn in the notebook and in saved pages. Built in:
            "canvas".
            "canvas": fastest, and the one for large data.
            "svg": vector shapes, so text stays crisp when zoomed or printed.
        pixel_ratio: Pixels drawn per CSS pixel. Built in: "auto".
            "auto": the screen's own in the notebook, 2 for images and 1 for videos.
            A number applies everywhere: 3 for print, 2 for a sharp video.

    Raises:
        ValueError: theme, renderer or pixel_ratio is not one of the values above.

    Examples:
        >>> set_defaults(theme="academic", width=600, height=360)
        >>> bar(x=["a", "b", "c"], y=[3, 1, 2])

        Back to the built-in defaults:

        >>> set_defaults()

        Charts that fill the width of an app's page, in one font:

        >>> set_defaults(width="100%", theme=theme("light", font="Inter"))
        >>> set_defaults()

    See Also:
        theme: a look with its font, colours or keys changed, to set here.
        Chart.with_options: one chart's copy with other settings, leaving the rest alone.
    """
    global _defaults
    given = dict(width=width, height=height, theme=theme, renderer=renderer, pixel_ratio=pixel_ratio)
    _defaults = _defaults.replace(**given) if any(value is not None for value in given.values()) else BUILT_IN


def _offline() -> bool:
    return os.environ.get('NOTECHARTS_OFFLINE', '') not in ('', '0')


def _pixels(size: str) -> int | None:
    return int(float(size[:-2])) if size.endswith('px') else None
