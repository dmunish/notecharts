import base64
import hashlib
import json
import os
import re
import tempfile
import uuid
import webbrowser
from collections import Counter
import dataclasses
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, get_args

from IPython import get_ipython
from IPython.display import display

from ._assets import FONT_WEIGHTS, LIBRARIES, TROUBLESHOOTING, Source, embed_fonts, font_stylesheet, library_urls
from ._code import _ROWS, Code
from ._code import source as _source
from ._codec import compress
from ._export import render_image, render_pdf, render_video
from ._html import DRAWING
from ._html import fragment as _fragment
from ._html import page as _page
from ._merge import merge
from ._typos import _warn, check
from ._video import encode
from .js import DATA_KEYS, is_flat, is_records, to_json, to_plain
from .option import Option
from .themes import LOOKS, THEMES, Look, ThemeName, look_of

if TYPE_CHECKING:
    from .widget import ChartWidget

Renderer = Literal['canvas', 'svg']
ImageFormat = Literal['png', 'jpeg', 'jpg', 'svg', 'pdf']
VideoFormat = Literal['gif', 'mp4', 'webp']
SaveFormat = Literal['html', ImageFormat, VideoFormat]

_GENERIC_FONTS = {'serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui', 'ui-serif',
                  'ui-sans-serif', 'ui-monospace', 'ui-rounded', 'math', 'emoji', 'fangsong',
                  'inherit', 'initial', 'unset'}
_PIXEL_RATIOS = {None: None, 'video': 1}  # None: ECharts takes the screen's
# A length with its unit, a function such as calc(100% - 20px), or a keyword such as auto or fit-content.
_CSS_SIZE = re.compile(r'''(\d+\.?\d*|\.\d+)(px|%|in|cm|mm|q|pt|pc|r?em|r?ex|r?ch|r?cap|r?ic|r?lh|[sld]?v(w|h|i|b|min|max)
                              |cq(w|h|i|b|min|max))|0|[a-z-]+\(.+\)|auto|(min|max|fit)-content|stretch|inherit|initial|unset|revert''',
                       re.IGNORECASE | re.VERBOSE)
# Series that write nothing inside their marks unless a label says so.
_UNLABELLED = {'bar', 'line', 'scatter', 'effectScatter', 'boxplot', 'candlestick', 'heatmap', 'radar', 'lines', 'pie'}
_LABELLING = ('label', 'markPoint', 'markArea')  # keys that put text on a mark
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
    theme: ThemeName | dict = 'light'
    width: str | int = 700
    height: str | int = 500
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
            css = f'{size}px' if isinstance(size, (int, float)) else str(size).strip()
            if not _CSS_SIZE.fullmatch(css):
                raise ValueError(f'Invalid {name} {size!r}. Supported: pixels, such as 600, or a CSS size, such as "100%" or "40em".')
            object.__setattr__(self, name, css)

    def replace(self, **given: Any) -> 'Settings':
        """A copy with the settings in *given* that aren't None."""
        return dataclasses.replace(self, **{name: value for name, value in given.items() if value is not None})


BUILT_IN = Settings()
_defaults = BUILT_IN


def defaults() -> Settings:
    """The settings charts take when they give none of their own: set_defaults()'s, else the built-in."""
    return _defaults


def _setting(name: str) -> property:
    """A chart attribute for one of its settings, checked and converted by Settings when set."""
    def assign(chart: 'Chart', value: Any) -> None:
        chart._settings = dataclasses.replace(chart._settings, **{name: getattr(defaults(), name) if value is None else value})
    return property(lambda chart: getattr(chart._settings, name), assign)


class Image(bytes):
    """An image file's bytes, returned by Chart.to_image().

    It shows the image as a cell's last expression, at the chart's size.
    Write it to a file with Path("chart.png").write_bytes(image), or use
    Chart.save() instead.

    Guide: https://dmunish.github.io/notecharts/docs/images

    Attributes:
        format: "png", "jpeg", "svg" or "pdf".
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

    def _repr_pdf_(self):
        return bytes(self) if self.format == 'pdf' else None

    def __repr__(self):  # shown where a notebook can't show the format, such as a PDF in VS Code
        return f'<{type(self).__name__} {self.format}, {len(self) / 1024:,.0f} KB>'


class Video(Image):
    """A video file's bytes, returned by Chart.to_video().

    It plays, looping, as a cell's last expression, at the chart's size.
    Write it to a file with Path("chart.mp4").write_bytes(video), or use
    Chart.save() instead.

    Guide: https://dmunish.github.io/notecharts/docs/videos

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
    """Draw a chart from ECharts options, written as a Python dict.

    ```python
    Chart({
        "xAxis": {"type": "category", "data": ["Mon", "Tue", "Wed"]},
        "yAxis": {},
        "series": [{"type": "bar", "data": [120, 200, 150]}],
    })
    ```

    Write the options exactly as the ECharts docs and examples write them
    in JavaScript: https://echarts.apache.org/en/option.html. The chart
    shows itself as a cell's last expression; elsewhere, call show().

    Python values work anywhere in the options:

    - A pandas or polars DataFrame becomes rows, for dataset.source. A
      pandas index is dropped: call df.reset_index() to keep it.
    - Arrays, Series, Index and range become lists.
    - Dates and times become ISO text, which ECharts reads as the viewer's
      local time.
    - NaN, inf, NaT and pd.NA become null, which ECharts draws as a gap.
    - GeoJSON, a GeoDataFrame or a shapely shape becomes a map, wherever
      ECharts expects a map's name. There is no registerMap to call.
    - JS("...") is a JavaScript function, such as a formatter.
    - Decimal becomes a float, and pandas Period and Interval become text.

    A key that is close to one of ECharts' own, such as itemstyle for
    itemStyle, raises an OptionWarning. Other unknown keys pass quietly,
    since they may be newer than notecharts or from an extension.

    Change a chart by setting its attributes, named as the arguments are:
    chart.width = 600. None takes set_defaults()' value again, and sizes
    read back as CSS, such as "600px". Or edit chart.options in place: it
    holds plain dicts, lists, strings and numbers, with maps as GeoJSON.
    with_options() makes a changed copy.

    Guide: https://dmunish.github.io/notecharts/docs/options

    Args:
        options: The ECharts options, which override the theme.
            They are copied, never modified.

        theme: The look. By default "light", or what set_defaults() set.
            - "light": clean and modern, like a product dashboard: vivid
              colours and rounded bars on white.
            - "dark": light's dark twin, for dark notebooks and apps.
            - "editorial": a newspaper graphic: a serif headline, navy and
              brick colours, warm paper.
            - "academic": a journal figure: boxed axes, outlined bars, serif
              type and no animation.
            - "ink", "ink-dark": a poster in greys, with bold condensed type,
              for slides. Up to three series.
            - "studio": bright and playful on deep navy, for social posts.
            - "echarts", "echarts-dark": ECharts' own look, unchanged.
            - A theme dict, from theme() or the ECharts Theme Builder.

        width: The width, in pixels or as a CSS size such as "100%".
            By default 700, or what set_defaults() set. Images and videos
            need pixels.

        height: The height, in pixels or as a CSS size.
            By default 500, or what set_defaults() set. Use pixels in a
            notebook: a cell has no height for a percentage to fill.

        renderer: How the chart is drawn in the notebook and in saved pages.
            By default "canvas", or what set_defaults() set. Exports choose
            for themselves: SVG files are drawn as SVG, and everything else
            on a canvas.
            - "canvas": the fastest, and the one for large data.
            - "svg": vector shapes, so text stays crisp when zoomed or
              printed.

        pixel_ratio: How many pixels are drawn per CSS pixel.
            By default "auto", or what set_defaults() set.
            - "auto": the screen's own in the notebook, 2 for images and 1
              for videos, whose recording time grows with their pixels.
            - A number, used everywhere: 3 for print, 2 for a sharp video.

    Raises:
        TypeError: options is not a dict.

        ValueError: a setting is not one of the values above.

    Examples:
        A DataFrame as the dataset, each series picking its columns by name:

        >>> week = pd.DataFrame({"day": ["Mon", "Tue", "Wed"],
        ...                      "sales": [120, 200, 150], "costs": [90, 110, 120]})
        >>> chart = Chart({
        ...     "dataset": {"source": week},
        ...     "xAxis": {"type": "category"},
        ...     "yAxis": {},
        ...     "tooltip": {"trigger": "axis"},
        ...     "series": [{"type": "bar", "encode": {"x": "day", "y": "sales"}},
        ...                {"type": "line", "encode": {"x": "day", "y": "costs"}}],
        ... }, theme="editorial", width=600, height=360)
        >>> chart

        Changed in place, by its options and attributes:

        >>> chart.options["title"] = {"text": "Sales and costs"}
        >>> chart.width = 800
        >>> chart

    See Also:
        - bar: a chart from a DataFrame in one call, with options to read
          and adapt. line, scatter, histogram, boxplot, heatmap, pie and
          radar work the same way.
        - JS: JavaScript functions, such as formatters, inside options.
        - palette: colours for any colour option.
        - gradient: a colour that fades, for any colour option.
    """

    def __init__(
        self,
        options: Option | dict[str, Any],
        *,
        theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                       'echarts', 'echarts-dark'] | dict | None = None,
        width: str | int | None = None,
        height: str | int | None = None,
        renderer: Literal['canvas', 'svg'] | None = None,
        pixel_ratio: float | Literal['auto'] | None = None,
    ):
        if not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        self.options = to_plain(options)
        self._settings = defaults().replace(theme=theme, width=width, height=height, renderer=renderer,
                                            pixel_ratio=pixel_ratio)
        check(self.options)

    width = _setting('width')
    height = _setting('height')
    theme = _setting('theme')
    renderer = _setting('renderer')
    pixel_ratio = _setting('pixel_ratio')

    def with_options(
        self,
        options: Option | dict[str, Any] | None = None,
        /,
        *,
        theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                       'echarts', 'echarts-dark'] | dict | None = None,
        width: str | int | None = None,
        height: str | int | None = None,
        renderer: Literal['canvas', 'svg'] | None = None,
        pixel_ratio: float | Literal['auto'] | None = None,
    ) -> 'Chart':
        """Return a copy of the chart with options merged in, or other settings.

        ```python
        chart.with_options({"yAxis": {"name": "USD"}}, theme="dark")
        ```

        Use it to make variants of one chart, such as a dark one for a slide or
        an SVG one for print, or to add what a template's keywords don't cover.
        The chart itself stays as it is. bar(df, options=o) and
        bar(df).with_options(o) draw the same chart.

        Guide: https://dmunish.github.io/notecharts/docs/options

        Args:
            options: ECharts options merged over the chart's own.
                Dicts merge key by key; other values replace. A "series" dict
                applies to every series. By default, none.

            theme: The new look. By default, the chart's own.
                - "light": clean and modern, like a product dashboard: vivid
                  colours and rounded bars on white.
                - "dark": light's dark twin, for dark notebooks and apps.
                - "editorial": a newspaper graphic: a serif headline, navy and
                  brick colours, warm paper.
                - "academic": a journal figure: boxed axes, outlined bars, serif
                  type and no animation.
                - "ink", "ink-dark": a poster in greys, with bold condensed type,
                  for slides. Up to three series.
                - "studio": bright and playful on deep navy, for social posts.
                - "echarts", "echarts-dark": ECharts' own look, unchanged.
                - A theme dict, from theme() or the ECharts Theme Builder.

            width: The new width, in pixels or as a CSS size such as "100%".
                By default, the chart's own.

            height: The new height, in pixels or as a CSS size.
                By default, the chart's own.

            renderer: How the chart is drawn in the notebook and in saved pages.
                By default, the chart's own.
                - "canvas": the fastest, and the one for large data.
                - "svg": vector shapes, so text stays crisp when zoomed or
                  printed.

            pixel_ratio: Pixels drawn per CSS pixel. By default, the chart's own.
                - "auto": the screen's own in the notebook, 2 for images and 1
                  for videos.
                - A number, used everywhere: 3 for print, 2 for a sharp video.

        Returns:
            A new Chart, which shows itself as a cell's last expression.

        Raises:
            TypeError: options is not a dict.

            ValueError: a setting is not one of the values above.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> chart.with_options({"title": {"text": "Sales"},
            ...                     "yAxis": {"name": "USD"}})

            A label on every bar, through a "series" dict:

            >>> labels = {"show": True, "position": "top"}
            >>> chart.with_options({"series": {"label": labels}})

            Variants for a dark slide and for print:

            >>> chart.with_options(theme="dark", width=1000, height=500)
            >>> chart.with_options(renderer="svg", pixel_ratio=3)

        See Also:
            - theme: a look with its font, colours or keys changed.
            - set_defaults: the settings of every chart made after it.
        """
        if options is not None and not isinstance(options, dict):
            raise TypeError(f'options must be a dict, got {type(options).__name__}.')
        added = to_plain(options or {})
        chart = Chart.__new__(Chart)
        chart.options = to_plain(merge(self.options, added))
        chart._settings = self._settings.replace(theme=theme, width=width, height=height, renderer=renderer,
                                                 pixel_ratio=pixel_ratio)
        check(chart.options, added)  # only what was merged in: the chart's own options were checked when made
        return chart

    def show(self) -> None:
        """Show the chart: under the cell in a notebook, in the web browser elsewhere.

        ```python
        chart.show()
        ```

        A notebook shows a chart by itself when it is a cell's last expression.
        Call show() for one in a loop or in the middle of a cell.

        A script, or a Python or IPython prompt, opens each chart in a browser
        tab of its own and carries on. The page is a small file in the system's
        temporary folder, which loads ECharts and the fonts from the internet
        unless NOTECHARTS_OFFLINE=1 is set. To keep a page or send it, save()
        it instead.

        Where no browser opens, as on a server, a warning says where the page
        is.

        Guide: https://dmunish.github.io/notecharts/docs/#where-charts-show

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> chart.show()

            One chart after another:

            >>> for name, sales in {"North": [3, 1, 2], "South": [2, 4, 3]}.items():
            ...     bar(x=["Mon", "Tue", "Wed"], y=sales, title=name).show()

        See Also:
            - save: write a page, an image or a video to a file you keep.
            - widget: a chart Python can redraw and read clicks from.
        """
        if hasattr(get_ipython(), 'kernel'):  # the IPython terminal has a shell too, but can't draw HTML
            display(self)
            return
        with tempfile.NamedTemporaryFile('w', prefix='notecharts-', suffix='.html', encoding='utf-8',
                                         delete=False) as file:  # read by the browser after a script ends
            file.write(self.to_html(page=True, inline=_offline()))
        if not webbrowser.open(Path(file.name).as_uri()):
            _warn(f'No web browser opened, so the chart is not shown. Its page is {file.name}. '
                  f'See {TROUBLESHOOTING}no-web-browser-opened', UserWarning)

    def to_html(self, *, page: bool = False, inline: bool | None = None) -> str:
        """Return the chart as HTML: a fragment for a page of your own, or a page.

        Use a fragment in a template of your own, such as Flask, Dash or a
        static site. Use a whole page to serve or send the chart on its own;
        save("chart.html") writes one to a file.

        Guide: https://dmunish.github.io/notecharts/docs/web-pages

        Args:
            page: Return a whole page instead of a fragment.
                - False (default): a fragment, a <div> and a <script>.
                - True: a whole HTML document, which opens in any browser.

            inline: Build ECharts and the fonts into the HTML.
                By default, a whole page has them built in, and a fragment loads
                them from the internet unless the environment variable
                NOTECHARTS_OFFLINE=1 is set.
                - False: loaded from jsDelivr and Google Fonts. The page needs
                  internet, and the HTML stays a few kilobytes plus the data.
                - True: built into the HTML, which adds 1.5-3.5 MB, so it opens
                  without internet.

        Returns:
            The HTML, as a string.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150])
            >>> fragment = chart.to_html()

            A small page for a website, which loads ECharts from the internet:

            >>> page = chart.to_html(page=True, inline=False)

        See Also:
            - save: write the page, or an image or a video, to a file.
            - widget: a chart Python can redraw and read clicks from.
        """
        inline = (page or _offline()) if inline is None else inline
        fragment = self._html(source='inline' if inline else 'cdn')
        return _page(fragment) if page else fragment

    def to_image(self, format: Literal['png', 'jpeg', 'jpg', 'svg', 'pdf'] = 'png') -> Image:
        """Render the chart as an image.

        The chart is drawn in a headless browser on this machine, with animation
        off and without the toolbox. The first export starts the browser and
        caches ECharts and the fonts; later ones take under a second, offline
        too. On a machine without Chrome, Edge or Chromium, call
        install_browser() first.

        An image is width x height times pixel_ratio, which is 2 unless set: a
        600 x 360 chart gives a 1200 x 720 PNG. Give width and height in pixels.

        Guide: https://dmunish.github.io/notecharts/docs/images

        Args:
            format: The image format. By default, "png".
                - "png" (default): for notebooks, documents, slides and the web.
                - "jpeg" or "jpg": smaller for busy images, but text gets fuzzy
                  edges.
                - "svg": vector, for papers and print. It scales without
                  blurring, its text stays selectable, and it carries its fonts.
                - "pdf": vector too, as one page of the chart's size, for LaTeX
                  and for apps that don't take SVG. A 3D chart goes in as a
                  sharp image. JupyterLab shows it; elsewhere, save it.

        Returns:
            The image file's bytes, which show the image as a cell's last
            expression.

        Raises:
            RuntimeError: no browser could start (call install_browser(), or set
                NOTECHARTS_BROWSER to one), or the chart failed to render. The
                message has the JavaScript error.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150],
            ...             width=600, height=360)
            >>> chart.to_image()
            >>> chart.to_image("svg")

        See Also:
            - save: write an image, a video or a page to a file.
            - install_browser: how the browser is found, and one to download.
        """
        format = 'jpeg' if _choice(format, ImageFormat, 'format') == 'jpg' else format
        if format == 'pdf':
            return Image(self._pdf(), format, self.width, self.height)
        config, payload, parts = self._bundle(export=format)
        image = render_image(_page(_fragment(config, payload, parts, self.width, self.height)))
        # An SVG names its fonts, which the page loaded, so it carries them to where they aren't installed.
        if format == 'svg' and config['fonts']:
            image = embed_fonts(image, config['fonts']['families'])
        return Image(image, format, self.width, self.height)

    def to_video(self, format: Literal['gif', 'mp4', 'webp'] = 'gif', *, fps: float = 25,
                 duration: float | None = None) -> Video:
        """Record the chart's animation as a video.

        It records what ECharts animates: the chart's entry, and a timeline
        playing through its periods once. Set the motion in the options, as in
        ECharts: animationDuration, animationEasing, animationDelay and
        timeline.playInterval. A video comes out the same on every run and
        machine; a slow machine only takes longer.

        A video is width x height times pixel_ratio, which is 1 unless set.
        Give width and height in pixels, and pixel_ratio=2 for slides, at about
        twice the recording time.

        Encoding needs ffmpeg: one on PATH (Colab, conda and most Linux images
        have it), or pip install "notecharts[video]".

        Guide: https://dmunish.github.io/notecharts/docs/videos

        Args:
            format: The video format. By default, "gif".
                - "gif" (default): plays wherever images do, such as READMEs,
                  chat and email. 256 colours a frame, so gradients band.
                - "mp4": the smallest by far, for slides, social posts and pages.
                - "webp": lossless and smaller than a GIF, for the web and
                  GitHub. Not every app plays it.

            fps: Frames per second. By default 25, smooth for a chart's motion.
                More takes longer to record; fewer makes a smaller GIF.

            duration: Seconds to record. By default, until nothing moves.
                A timeline also reaches its last period, and one more second is
                recorded, so the finished chart can be read before a GIF loops.
                Endless motion, such as effectScatter ripples or ECharts-GL's
                autoRotate, needs a duration.

        Returns:
            The video file's bytes, which play as a cell's last expression.

        Raises:
            ValueError: fps or duration is not positive.

            RuntimeError: one of these, with the details in the message:
                - no ffmpeg with the format's encoder was found;
                - no browser could start;
                - the chart failed to render;
                - it was still animating after 60 seconds without a duration.

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150],
            ...             width=600, height=360)
            >>> chart.to_video("mp4", duration=2)

        See Also:
            - save: write the video to a file.
        """
        format = _choice(format, VideoFormat, 'format')
        if fps <= 0 or duration is not None and duration <= 0:
            raise ValueError('fps and duration must be positive.')
        recording = _page(self._html(export='video'))
        data = encode(format, fps, lambda: render_video(recording, fps, duration))
        return Video(data, format, self.width, self.height)

    def save(self, path: str | os.PathLike,
             format: Literal['png', 'jpeg', 'jpg', 'svg', 'pdf', 'gif', 'mp4', 'webp', 'html'] | None = None, *,
             fps: float | None = None, duration: float | None = None) -> None:
        """Write the chart to a file: an image, a video, or a page that opens offline.

        ```python
        chart.save("sales.png")
        ```

        Images and videos are made as by to_image() and to_video(). A page is
        to_html(page=True), with ECharts and the fonts built in (1.5-3.5 MB), so
        it opens in any browser without internet.

        Guide: https://dmunish.github.io/notecharts/docs/images

        Args:
            path: The file to write.

            format: The file format. By default, path's suffix.
                One of ".png", ".jpeg", ".jpg", ".svg", ".pdf", ".gif", ".mp4",
                ".webp" or ".html".

            fps: Frames per second. By default 25, smooth for a chart's motion.
                More takes longer to record; fewer makes a smaller GIF.

            duration: Seconds to record. By default, until nothing moves.
                A timeline also reaches its last period, and one more second is
                recorded, so the finished chart can be read before a GIF loops.
                Endless motion, such as effectScatter ripples or ECharts-GL's
                autoRotate, needs a duration.

        Raises:
            ValueError: the format is not one of those above, or path has no
                suffix to tell it from.

            TypeError: fps or duration is given for a format that isn't a video.

            RuntimeError: as for to_image() and to_video().

        Examples:
            >>> chart = bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150],
            ...             width=600, height=360)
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
        """Return the code that draws this chart with Chart(), to read and edit.

        Use it to see the options a template built, and to carry on from them
        when options= and with_options() aren't enough. The code is a plain
        Chart() call with every option written out, so it no longer needs the
        template. Settings that differ from the built-in defaults are written
        too, so the code draws the same chart in any notebook.

        Guide: https://dmunish.github.io/notecharts/docs/quickstart

        Args:
            data: Write every row of each table, however long.
                By default, a long table shows its first rows and says how many
                more there are, so the options stay readable; that code draws
                only the rows shown.

        Returns:
            The Python code, a string that shows as highlighted code as a cell's
            last expression.

        Examples:
            >>> bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150]).to_python()

            Every row, ready to save as a script:

            >>> code = line(x=list(range(10)), y=list(range(10))).to_python(data=True)

        See Also:
            - to_js: the same chart as JavaScript, for a web page.
            - from_js: Python code from an ECharts example in JavaScript.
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

        Use it to hand a chart from a notebook to a web app or a front-end team.
        The code draws the same chart with ECharts alone, without notecharts. It
        registers the chart's theme and maps, and says which fonts the page must
        load and what size the chart's element needs. Every row of data is
        written. Fitting text to the width, and picking black or white for the
        labels inside a heatmap's cells, is notecharts' own work, so there a
        long title runs on, ECharts drops the category names that don't fit,
        numbers can touch on a narrow axis, and some labels stand out less.

        Guide: https://dmunish.github.io/notecharts/docs/web-pages

        Returns:
            The JavaScript code, a string that shows as highlighted code as a
            cell's last expression.

        Examples:
            >>> bar(x=["Mon", "Tue", "Wed"], y=[120, 200, 150]).to_js()

        See Also:
            - to_python: the same chart as Python code.
            - to_html: the chart as HTML, which loads ECharts by itself.
        """
        theme = THEMES[self.theme] if isinstance(self.theme, str) else self.theme
        name = {'echarts': None, 'echarts-dark': 'dark'}.get(self.theme, 'notecharts') if isinstance(self.theme, str) else 'notecharts'
        found = scan(_fit_bands(self.options, look_of(self.theme)), theme)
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
        """Return the chart as a live widget that Python can redraw and read clicks from.

        Show the widget as a cell's last expression, then call its update() with
        new options or a new Chart: ECharts animates from one to the other. Its
        clicked attribute holds the last item clicked.

        The running kernel draws a widget, so a notebook reopened without
        running it, or exported to HTML, shows no chart there. For a chart that
        stays, redraw an ordinary one with display(chart, display_id=True).

        Needs pip install "notecharts[widget]".

        Guide: https://dmunish.github.io/notecharts/docs/clicks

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

    def _bundle(self, export: str | None = None, source: Source | None = None) -> tuple[dict[str, Any], str, frozenset[str]]:
        """The config and the payload that chart.js's function takes, and the parts of it they need: every
        output is made from them."""
        source = source or ('cache' if export else 'inline' if _offline() else 'cdn')
        theme = THEMES[self.theme] if isinstance(self.theme, str) else to_plain(self.theme)
        look = look_of(self.theme)
        found = scan(_fit_bands(self.options, look), theme)
        families = found.fonts
        names = [name for name in LIBRARIES if name != 'echarts-gl' or found.uses_gl]
        config = {
            'id': f'notecharts-{uuid.uuid4().hex}',
            'libraries': library_urls(names, source),
            'fonts': {
                'stylesheet': font_stylesheet(families, source),
                'families': families, 'weights': FONT_WEIGHTS,
            } if families else None,
            # The SVG renderer ignores getDataURL's type, so raster images need canvas.
            'renderer': self.renderer if export is None else ('svg' if export == 'svg' else 'canvas'),
            'devicePixelRatio': _PIXEL_RATIOS.get(export, 2) if self.pixel_ratio == 'auto' else self.pixel_ratio,
            'export': export,
            'bands': _bands(self.options, look),
        }
        payload, decoder = compress({'options': found.options, 'maps': found.maps, 'theme': theme})
        exports = {'export'} | ({'video'} if export == 'video' else set()) if export else set()
        return config, payload, frozenset(found.parts | decoder | exports)

    def _pdf(self) -> bytes:
        if scan(self.options, {}).uses_gl:  # drawn on a canvas alone, so an image: 4 pixels to one is 384 dpi
            ratio = 4 if self.pixel_ratio == 'auto' else self.pixel_ratio
            image = self.with_options(pixel_ratio=ratio).to_image()
            width, height = (int.from_bytes(image[at:at + 4], 'big') / ratio for at in (16, 20))
            return render_pdf(f'<img src="data:image/png;base64,{base64.b64encode(image).decode()}">', width, height)
        svg = self.to_image('svg').decode()
        width, height = (float(re.search(rf'<svg[^>]* {side}="([\d.]+)', svg)[1]) for side in ('width', 'height'))
        return render_pdf(svg.replace('<svg', '<svg preserveAspectRatio="none"', 1), width, height)

    def _html(self, export: str | None = None, source: Source | None = None) -> str:
        return _fragment(*self._bundle(export, source), self.width, self.height)


def _bands(options: dict, look: Look) -> dict[str, int]:
    """The bands around the plot, in *look*'s sizes, for the title, subtitle and legend that *options* show."""
    titles = options.get('title')
    subtitle = any(isinstance(t, dict) and t.get('show', True) and t.get('subtext')
                   for t in (titles if isinstance(titles, list) else [titles]))
    # A look with its legend above puts a visualMap's key beside the title, in the title's band.
    return look.bands(_shown(titles) or _shown(options.get('visualMap')) and look.above, subtitle, _shown(options.get('legend')))


def _fit_bands(options: dict, look: Look = LOOKS['light']) -> dict:
    """*options* with the bands around the plot fitted to what the chart shows, in *look*'s sizes: the theme
    holds a one-line title's and a legend's, so a missing title or legend gives its band back and a
    subtitle takes one. A legend above the plot moves with the title; a single grid's top and bottom
    follow, and so do a pie's (_fit_pies), and a zoom slider across the bottom gets its own band. A
    position the options give stays, and several grids are left alone. ECharts shows a title or legend
    that is given unless it says show: False."""
    legend, key = options.get('legend'), _shown(options.get('visualMap'))
    fitted, full = _bands(options, look), look.bands()
    if (look.above and isinstance(legend, dict) and fitted['legend'] != full['legend']
            and not {'top', 'bottom'} & legend.keys()):
        options = {**options, 'legend': legend | {'top': fitted['legend']}}
    grid = options.get('grid') or {}
    if 'xAxis' not in options:
        return _fit_pies(options, {k: fitted[k] for k in ('top', 'bottom') if fitted[k] != full[k]})
    if isinstance(grid, list):
        return options
    if key and not look.above:
        fitted['bottom'] = 80
    if _slider(zoom := options.get('dataZoom')):
        fitted['bottom'] += _SLIDER
        if _shown(legend) and not look.above:  # the legend keeps the bottom edge; the slider goes above it
            fitted['bottom'] += _GAP
            lift = lambda z: z | {'bottom': look.legend + _GAP} if _slider(z) else z  # noqa: E731
            options = {**options, 'dataZoom': [lift(z) for z in zoom] if isinstance(zoom, list) else lift(zoom)}
    bands = {k: fitted[k] for k in ('top', 'bottom') if fitted[k] != full[k] and k not in grid}
    return {**options, 'grid': grid | bands} if bands else options


def _fit_pies(options: dict, bands: dict) -> dict:
    """*options* with each pie series given *bands*, the plot's top and bottom where they differ from the
    theme's, unless it states its own. A look's pies fill the plot's band, as its grid does; one that states
    its center is placed on the whole canvas, as ECharts places it, so a label set at its middle stays there."""
    series = options.get('series')
    pie = lambda s: isinstance(s, dict) and s.get('type') == 'pie'  # noqa: E731
    if not any(map(pie, series if isinstance(series, list) else [series])):
        return options
    fit = lambda s: ({'top': 0, 'bottom': 0} if 'center' in s else bands) | s if pie(s) else s  # noqa: E731
    return {**options, 'series': [fit(s) for s in series] if isinstance(series, list) else fit(series)}


_SLIDER = 40  # ECharts' zoom slider, 30 px tall, and the gap above it
_GAP = 12  # between a slider and a legend below it


def _slider(zoom: Any) -> bool:
    """Whether *zoom* (dataZoom: a dict, a list of them, or None) shows a slider across the bottom, where it
    would cover the x axis' labels. ECharts' default type is the slider."""
    return any(isinstance(z, dict) and z.get('type', 'slider') == 'slider' and z.get('show', True)
               and z.get('orient') != 'vertical' and not {'top', 'bottom'} & z.keys()
               for z in (zoom if isinstance(zoom, list) else [zoom]))


def _shown(component: Any) -> bool:
    """Whether ECharts shows a title or a legend given as *component* (a dict, a list of them, or None)."""
    return any(isinstance(c, dict) and c.get('show', True) for c in (component if isinstance(component, list) else [component]))


@dataclass
class Scan:
    """What the browser needs to know about a chart, found in one pass over its options."""
    options: Any  # a copy with each GeoJSON value replaced by its name in maps
    maps: dict[str, Any]
    fonts: list[str]  # the non-generic families named by fontFamily, in order of appearance
    uses_gl: bool  # an ECharts-GL component or series (``*3D``, ``*GL``, ``surface``)
    parts: set[str]  # of chart.js, for what depends on the options (_parts)


def scan(options: Any, theme: Any = None) -> Scan:
    """Walk *options* once, and *theme* for its fonts. Inside ``data`` and ``source``, which hold data, not
    options, and in the theme, no map or GL component is looked for, but a font (an item's own label)
    still counts. Maps are lifted as the walk meets them and not entered, so a feature's own ``type`` or
    ``fontFamily`` property doesn't count as an option."""
    maps: dict[str, Any] = {}
    fonts: dict[str, None] = {}
    uses_gl = labels = False

    def walk(node: Any, inert: bool, within: str | None = None) -> Any:
        nonlocal uses_gl, labels
        if isinstance(node, list):
            if is_flat(node) or inert and is_records(node, {'fontFamily', *_LABELLING}):  # shared, not copied
                return node
            return [walk(item, inert, within) if isinstance(item, (dict, list)) else item for item in node]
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
            # An axisPointer's label isn't on a mark
            labels = labels or key in _LABELLING and within != 'axisPointer'
            copy[key] = walk(value, inert or key in DATA_KEYS, key) if isinstance(value, (dict, list)) else value
        return copy

    lifted = walk(options, False)
    parts = _parts(options) | ({'labels'} if labels else set())
    if isinstance(theme, dict):
        walk(theme, True)
        # Every look styles labels; a theme of the user's own may show them too
        styles = [style for kind in _UNLABELLED if isinstance(style := theme.get(kind), dict)]
        if any(isinstance(label := style.get('label'), dict) and label.get('show')
               for style in styles + [style.get('emphasis') or {} for style in styles]):
            parts.add('labels')
    return Scan(lifted, maps, list(fonts), uses_gl, parts)


def _parts(options: dict) -> set[str]:
    """The parts of chart.js that *options* may need, going by the components in them, in a timeline's
    options and in media queries. One too many costs bytes; one too few would draw another chart, so what
    can't be told here (a JS value) counts as needed."""
    base = options.get('baseOption')
    states = [options, base, *_listed(options.get('options')), *(
        medium.get('option') for medium in _listed(options.get('media')) if isinstance(medium, dict))]
    parts = set()
    for state in states:
        if not isinstance(state, dict):
            if state is not None:
                return set(DRAWING)
            continue
        axes, series = _listed(state.get('xAxis')), _listed(state.get('series'))
        if not all(isinstance(item, dict) for item in axes + series):
            return set(DRAWING)
        if state.get('title'):
            parts.add('title')
        for axis in axes:
            kind = axis.get('type') or ('category' if 'data' in axis else 'value')  # as ECharts decides
            parts |= {'category': {'names'}, 'value': {'numbers'}, 'time': set(), 'log': set()}.get(kind, {'names', 'numbers'})
        for one in series:
            if one.get('type') == 'pie':
                parts.add('pie')
            if one.get('type') not in _UNLABELLED:
                parts.add('labels')
    return parts


def _listed(value: Any) -> list:
    return value if isinstance(value, list) else [] if value is None else [value]


def set_defaults(
    *,
    theme: Literal['light', 'dark', 'editorial', 'academic', 'ink', 'ink-dark', 'studio',
                   'echarts', 'echarts-dark'] | dict | None = None,
    width: str | int | None = None,
    height: str | int | None = None,
    renderer: Literal['canvas', 'svg'] | None = None,
    pixel_ratio: float | Literal['auto'] | None = None,
) -> None:
    """Set the look and size of every chart made after it.

    ```python
    set_defaults(theme="academic", width=600, height=360)
    ```

    Call it once at the top of a notebook instead of on every chart. A
    chart's own arguments still win, and charts already made keep their
    settings. Only appearance can be set this way, never bins or axis
    types, so a cell draws the same data the same way in any notebook.

    Each call changes only the settings it gives. Called with none, it
    restores the built-in defaults.

    Guide: https://dmunish.github.io/notecharts/docs/looks#one-look-for-every-chart

    Args:
        theme: The look. Built in: "light".
            - "light": clean and modern, like a product dashboard: vivid
              colours and rounded bars on white.
            - "dark": light's dark twin, for dark notebooks and apps.
            - "editorial": a newspaper graphic: a serif headline, navy and
              brick colours, warm paper.
            - "academic": a journal figure: boxed axes, outlined bars, serif
              type and no animation.
            - "ink", "ink-dark": a poster in greys, with bold condensed type,
              for slides. Up to three series.
            - "studio": bright and playful on deep navy, for social posts.
            - "echarts", "echarts-dark": ECharts' own look, unchanged.
            - A theme dict, from theme() or the ECharts Theme Builder.

        width: The width, in pixels or as a CSS size. Built in: 700.
            "100%" fills the cell or the page. Images and videos need
            pixels.

        height: Pixels, or a CSS size. Built in: 500.

        renderer: How charts are drawn in the notebook and in saved pages.
            Built in: "canvas".
            - "canvas": the fastest, and the one for large data.
            - "svg": vector shapes, so text stays crisp when zoomed or
              printed.

        pixel_ratio: Pixels drawn per CSS pixel. Built in: "auto".
            - "auto": the screen's own in the notebook, 2 for images and 1
              for videos.
            - A number, used everywhere: 3 for print, 2 for a sharp video.

    Raises:
        ValueError: a setting is not one of the values above.

    Examples:
        >>> set_defaults(theme="academic", width=600, height=360)
        >>> bar(x=["a", "b", "c"], y=[3, 1, 2])

        Back to the built-in defaults:

        >>> set_defaults()

        Charts that fill an app's page, in one font:

        >>> set_defaults(width="100%", theme=theme("light", font="Inter"))
        >>> set_defaults()

    See Also:
        - theme: a look with its font, colours or keys changed, to set here.
        - Chart.with_options: one chart's copy with other settings.
    """
    global _defaults
    given = dict(theme=theme, width=width, height=height, renderer=renderer, pixel_ratio=pixel_ratio)
    _defaults = _defaults.replace(**given) if any(value is not None for value in given.values()) else BUILT_IN


def _offline() -> bool:
    return os.environ.get('NOTECHARTS_OFFLINE', '') not in ('', '0')


def _pixels(size: str) -> int | None:
    return int(float(size[:-2])) if size.endswith('px') else None
