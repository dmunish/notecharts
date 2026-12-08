# AGENTS.md

**notecharts** renders Apache ECharts in Jupyter, VS Code, and Colab. You write ECharts options exactly as they appear in the official docs, as a Python dict. notecharts handles loading the libraries, Google Fonts, palettes, compressing the payload, and exporting to images. The goals are an API that is thin and unsurprising, small and clean code, and fast rendering.

## Repo structure

```
notecharts/
  __init__.py        public API; __version__ comes from the installed metadata (pyproject.toml holds it)
  chart.py           Chart (to_html / to_image / save), Image, GeoJSON map naming
  chart.js           everything that runs in the browser: decode, load libraries and fonts, render
  js.py              JS, to_plain (JSON-ready copy), script-safe to_json / to_js
  themes.py          built-in ECharts theme objects, including the notecharts look
  templates.py       bar, line, scatter, histogram, boxplot, heatmap, pie, radar: data -> plain options
  _merge.py          deep merge used by themes and template overrides
  _pandas.py         pandas plotting backend (entry point pandas_plotting_backends): df.plot -> templates
  _codec.py          compact payload encoder (columnar tables + deflate + base64); chart.js decodes it
  _assets.py         library and Google Fonts URLs (one source of truth) and cached copies for exports and offline pages
  _export.py         image export: finds a local Chromium and drives it headless over the DevTools protocol; records video frames
  _video.py          video export: finds an ffmpeg with the format's encoder and encodes the frames (GIF, MP4, WebP)
  widget.py          Chart.widget(): an anywidget around chart.js, updated from Python (optional extra)
  option.py          Option, a plain dict at runtime
  option.pyi         GENERATED types and docs for Option; never edit by hand
  palette/           palette()/gradient() (_palette), colour maths (_color), names (_catalog), browse_palettes (_browser)
skills/notecharts/   agent skill: SKILL.md (workflow, chart choice, rules, API overview); references/ patterns, looks, features, recipes, api; evals/
scripts/             generate_option.py, which writes option.pyi from the ECharts docs
tests/               pytest; conftest's run_js runs a chart's real chart.js in Node with stubs
examples/            notebooks used by the README gallery
```

## Pipeline

`Chart(options)` copies the options with `to_plain`: DataFrames become row objects, numpy/pandas values become lists, dates become ISO strings, and NaN becomes `None`. `Chart._html()` then writes one HTML fragment: a `<div>` and a `<script>` that calls `chart.js`'s function with two arguments:

- **`config`:** JSON with the element id, the URLs of the libraries this chart needs, theme object, fonts (stylesheet, families, weights), renderer, pixel ratio and export format.
- **`payload`:** `{options, maps}`, compressed by `_codec.compress`. `maps` holds the GeoJSON values lifted out of the options.

In the browser, `chart.js`:

1. starts loading the fonts, and loads ECharts, then ECharts-GL when used, once per page;
2. decodes the payload (base64, then the browser's own `DecompressionStream`);
3. waits for the fonts;
4. registers maps and renders with the theme. It resizes with its container, and shows any error in the chart's place.

Libraries and fonts come from one of three sources (`_assets.Source`): the CDN and Google in notebooks, cached `file://` copies for exports, or `data:` URLs of those copies for `save("x.html")` and `NOTECHARTS_OFFLINE`, which then need no internet.

`to_image` builds the same fragment in export mode, inside the same page template (`_PAGE`) that `save` writes. `_export.render_image` loads it in a headless browser that stays open between exports and reads back the image (or the error) that `chart.js` writes into the DOM.

`to_video` builds the fragment in video mode: `chart.js` stops the page's clock before ECharts loads, and `_export.render_video` steps it one frame at a time, collecting PNGs that `_video.encode` pipes to ffmpeg.

`Chart.widget()` sends the same `config` and payload to an anywidget whose ESM is `chart.js` plus a `render` that calls it again on every `update()`.

## Architecture principles

- **A superset of ECharts.** Compatibility runs inward: examples from the ECharts docs, the gallery and the web must work here unchanged, but options written here needn't paste back into JavaScript.
  - Mirror ECharts' option *schema* exactly. Never rename keys, reshape values, or resolve a value by where it sits.
  - Python values may stand in for the JSON ECharts expects, **recognised by their type**: DataFrames as rows, arrays as lists, dates as strings, GeoJSON and `__geo_interface__` objects as maps (named for ECharts automatically).
  - Translate JavaScript runtime mechanics into Python idioms instead of copying them. There's no `registerMap` global state, and themes go to `theme=`.
  - Beyond that, Python adds helper functions that return plain values (`palette()`, `gradient()`, the templates), and `JS`, the one marker object, because functions can't be JSON.
- **Minimal code.** Prefer a few clear lines and the standard library over hand-written helpers. Delete dead code; don't keep it "just in case".
- **One source of truth.** Each fact lives in one place: versions, CDN URLs, codec constants, style tokens. Duplicating it causes drift, as when the exporter and the notebook rendered different backgrounds.
- **No special cases.** If something needs a workaround, fix the abstraction it comes from instead. If the workaround really can't be avoided, record the reason below, not in comments scattered through the code.
- **Never mutate user input.** Work on the `to_plain` copy.
- **Lossless or untouched.** An optimization such as the columnar codec must either reproduce the data exactly or leave it alone.
- **Consistent public API.** Use snake_case Python names, and use `Literal` aliases for enumerated parameters. All templates should accept data the same way.
- **The skill follows the API.** When the public API or a default changes, update `skills/notecharts` in the same docs commit. `tests/test_skill.py` runs every page's code blocks in order like notebook cells, renders every chart they show in a real browser (`NOTECHARTS_SKILL_IMAGES=<folder>` keeps the PNGs, so they can be looked at), checks every link and heading anchor, and lints the examples against the skill's rules.
- **Each rule in the skill is stated once,** in SKILL.md's Rules table and its "Before you show it" questions; the references link there instead of rephrasing. Rules restated in three files drifted until the examples contradicted them. A new rule that code can check gets a check in `RULES` in `tests/test_skill.py`. Patterns take every colour from the six roles each look defines in looks.md (`ACCENT`, `ACCENT2`, `GREY`, `DOWN`, `INK`, `MUTED`), so they work in any look, light or dark.
- **Comments are rare.** Write them only for why something is done, never for what the code does. Put lessons that apply generally in this file instead.

## Lessons and invariants

- **Codec contract:** `_codec.py` encodes and `chart.js`'s `decode` reverses it, so their shape and column constants must match.
  - A table is columnarized only when it has at least 4 rows and each column's non-null values are all finite numbers or all strings. Everything else stays JSON.
  - Nulls are stored as a list of positions, so one gap (a NaN) doesn't disable packing for a whole table.
  - Strings that are ISO timestamps of one shape (as `to_plain` writes them) are stored as delta-coded days, seconds or microseconds since 1970. `chart.js` must rebuild the *identical* text, because ECharts reads a timestamp without a timezone as local time. The shape fixes every field's width, so any real date or time in it comes back unchanged. A zero fraction (`.000000`), which `isoformat()` leaves out, keeps the column as strings, and so do hour 24 and a date that doesn't exist.
  - Speed comes from the standard library's C code, not from Python loops: the shapes are checked by translating every digit to `0` in the joined column, `fromisoformat` parses the values, and `map` with `operator` functions scales and compares numbers. A regular expression over the column took 150 ms per 100k values, and formatting each value back took 0.4 s. `chart.js` formats dates with integer arithmetic (civil-from-days) instead of `Date.toISOString`, 4× faster, and reuses a day's text while it repeats. Encoding 100k timestamps went from 1.1 s to 0.45 s and decoding from 345 ms to 55 ms, with byte-identical payloads.
  - Measured against plain JSON written into the page (no tables, compression or base64): 100k timestamps are 4.6 MB as JSON and 170 KB encoded, and a 20k-point scatter 845 KB and 401 KB, for the same decode time (50–60 ms and about 20 ms). Encoding costs about 0.2 s more on the timestamps and is faster on floats, whose `repr` is slow in `json`. GeoJSON has no tables, so deflate alone halves it (648 to 351 KB). Size matters most here: it is what the notebook stores, the kernel sends, and an exported page weighs.
  - Integers stay below 2**51, so zigzagged deltas stay JS-safe.
  - The header length is in UTF-8 bytes, not characters.
  - The text is JSON unless the tree holds `JS` values; a flag byte says which.
  - Deflate (level 4) and base64, measured on real charts: after the columnar tables, zstd compressed no smaller, and needed a C extension plus fzstd in the browser. Plain JSON with any compressor came out 1.3–4× larger on tables and time series, so the tables stay. Z85 ran in Python and needed escaping in a `<script>`; base64 is C and needs none.
  - `tests/test_chart.py::test_options_reach_echarts_unchanged` guards all of this.
- **No template placeholders.** `chart.js` is a plain function. Python passes it a JSON `config` and a `payload`, so data is never scanned or substituted as text.
- **`JS` values** are spliced in as raw JavaScript after JSON encoding (`to_js`), so a payload holding one is evaluated with `new Function`. Every other payload is read with `JSON.parse`, so it also renders where a Content Security Policy forbids eval. `JS` works in every export format, because exports run in a real browser.
- **Script safety:** everything written into a `<script>` goes through `to_json` / `to_js`, which escape `<`, `>` and `&`. Base64 never contains them, so the compressed string needs no escaping.
- **Maps:** any dict whose `type` is a GeoJSON type (`FeatureCollection`, `Feature` or a geometry) outside `data` and `source` (data, not options, and the bulk of a large chart) is lifted into the payload's maps, under a content-hash name, and replaced by that name. No ECharts option uses those capitalised types, and a map used twice is embedded once. SVG maps (`{"svg": ...}`) don't identify themselves this way, so they aren't supported until someone needs them.
- **Libraries load once per page.** `window.__notecharts` holds a promise per URL, and a library whose global already exists is skipped.
- **ECharts-GL loads only when used**, because it's 640 KB. `_uses_gl` looks for a `type` ending in `3D` or `GL` or equal to `surface`, or a `globe`, `geo3D`, `mapbox3D` or `grid3D` key, anywhere but inside `data` and `source`, which are data, not options.
- **RequireJS (classic Jupyter, VS Code):** a UMD bundle registers an anonymous AMD module there instead of a global. So when `define.amd` exists, libraries are fetched and run with `define`, `module`, `exports` and `require` hidden. Otherwise a `<script>` tag is used, which also works for exports' `file://` URLs.
- **Fonts:** Python finds the families in the options' and the theme's `fontFamily` values (`_font_families`), and `chart.js` loads the stylesheet `config` names and waits for each family and weight. Names Google doesn't serve fail quietly and may still be installed locally.
  - Notebooks use Google's stylesheet. Exports and offline pages use a cached copy (`font_stylesheet(families, source)`) with the fonts inlined as `data:` URIs, because Chromium blocks fonts from `file://` URLs (CORS). When it can't be downloaded, they fall back to installed fonts.
  - The cached copy asks for woff2 with a browser's User-Agent (Google sends TTF to anything else, 9× larger), and merges faces that share a file into one spanning their weights, because Google lists a variable font once per weight. A saved page with the paper look went from 4.9 MB to 1.9 MB.
  - It requests and preloads weights 300–800: Google serves the ones a family has and ignores the rest, and canvas text drawn before a weight arrives is never redrawn in it.
  - A family name containing a digit must be quoted (`"'Source Serif 4', serif"`). Unquoted, the canvas font declaration is invalid and the text falls back to 10 px sans.
- **Exporting:**
  - Exports use the same `chart.js` as the notebook, so there is one rendering path. Don't add a second one, such as ECharts server-side rendering in a JS engine: it can't do 3D and only estimates font metrics.
  - PNG and JPEG must use the canvas renderer, because ECharts' SVG renderer ignores `getDataURL`'s `type`.
  - Let `getDataURL` take the background from the option or theme, and exclude the toolbox.
  - Exports switch animation off (under `baseOption` for a timeline), then capture one second after `setOption`, measured on the headless browser's virtual clock, which advances only when the page is idle. The wait costs no real time. ECharts-GL draws on later frames and loads its label textures asynchronously, so an immediate capture showed 3D charts with the camera inside the data. ECharts' `finished` event can't be used for this: it fires before GL draws.
  - Libraries and fonts come from the local cache (`_assets.py`), never the network, because per-export fetches proved flaky. A library that isn't cached and can't be downloaded raises an `OSError` naming the cache folder.
  - The browser reads no files itself. The page is served from memory at a fixed `file://` URL, and every `file://` request is intercepted (`Fetch.enable`) and answered by Python, because Snap and Flatpak browsers can see neither the temporary folder nor `~/.cache`. Encoded files are cached by modification time and size, which keeps exports within a few hundredths of a second of reading from disk. An inline page (libraries as `data:` URLs) was out: 8 s per export on the virtual clock against 0.8 s.
  - One browser serves every export. It is driven over the DevTools protocol (`websocket-client`, since the standard library has no WebSocket client), each export in a new tab, and it closes after `_IDLE_SECONDS` without one. A dead browser is replaced once per export. The virtual clock comes from `Emulation.setVirtualTimePolicy` (`pauseIfNetworkFetchesPending` with a budget), the mechanism behind `--virtual-time-budget`. Reusing the browser took exports from 2.0 s to 0.7 s (2D) and 2.4 s to 1.1 s (3D) on Windows.
- **Video:**
  - Headless Chromium's virtual clock draws no animation frames: stepping it showed a chart's first and last states only. So in video mode `chart.js` replaces `requestAnimationFrame`, `Date`, `performance.now` and `setTimeout` (a timeline plays on it) before ECharts loads, and `__notechartsFrame(ms)` advances that clock and runs the queued frames. Every frame then depends on its time alone: a video is the same file on every run and machine, and a slow machine only takes longer. Recording tools such as timesnap do the same.
  - Video mode attaches no `ResizeObserver`: its first callback resized the chart, which ended the entry animation before the first frame.
  - A frame is captured only when ECharts fired `rendered` since the last one; otherwise the previous PNG is repeated. In a bar race only 23 of 100 frames changed. The chart has finished when a frame drew nothing, `zr.animation.isFinished()`, and a playing timeline has reached its last period. ECharts-GL's `autoRotate` isn't a zrender animation, so the "drew nothing" check is what keeps it from counting as finished. A timeline plays once (`loop: false`): bar races set `animationDurationUpdate` to the whole `playInterval`, so a looping timeline restarted before its last animation finished. Endless motion stops at `_LONGEST_SECONDS` with an error asking for `duration`.
  - Frames read back as PNG through `getDataURL`, 18 ms each at 740 × 500: JPEG would re-encode its artifacts, WebP took 73 ms, and raw pixels are 75× larger to send over the protocol. A transparent background is filled white, because MP4 has no alpha and GIF only one bit.
  - Frames stay in memory as PNG bytes (about 20 KB each) and are piped to ffmpeg once recording ends: ffmpeg's numbered-file input added 2.4 s to 136 frames on Windows, against 0.9 s piped. A GIF takes two passes (`palettegen`, then `paletteuse=diff_mode=rectangle`) with one palette: a palette per frame was 3.5× larger and slower (901 KB, 6.9 s against 261 KB, 2.0 s), and one palette in a single pass kept every decoded frame in memory, gigabytes for a long race at `pixel_ratio=2`. WebP is lossless at `compression_level` 2: as small as the default 4 and twice as fast.
  - ffmpeg runs as a subprocess, found by `find_ffmpeg(format)`: the first of `PATH` and `imageio-ffmpeg` (the `video` extra) whose `-encoders` lists the format's encoder, checked once per process, because minimal builds (Fedora's ffmpeg-free, slim Docker images) lack libx264. `imageio-ffmpeg` won over PyAV: both bundle libx264, libwebp and the palette filters, but PyAV runs FFmpeg in-process through its own API, so it would be a second encoding path beside a `PATH` ffmpeg, and frames arrive as PNGs either way. Browsers come from `install_browser()` and ffmpeg from pip, as in the ecosystem (Playwright, Kaleido 1; moviepy, manim): Chromium has no official PyPI build and needs security updates, while ffmpeg has no official binaries for us to download but a maintained wheel.
- **Browser discovery (`find_browser`):** the order is `$NOTECHARTS_BROWSER`, then the headless shell `install_browser()` downloaded, then `PATH`, then known install locations, newest version first. On Windows the WebView2 runtime comes first because it ships with the OS. Mainstream browsers come before Vivaldi, Opera and the like, which matter only when nothing else is installed.
  - `install_browser()` downloads Google's Chrome headless shell, the latest stable build from Chrome for Testing's index (not pinned, so it gets security fixes), into `cache_dir()`, replacing older versions. It is built for this: it renders the same as Chrome, starts in under a second, and exported 2D charts in 0.55 s against Edge's 0.85 s. On Linux it links to about twenty system libraries (`_SHELL_LIBRARIES`, from `readelf -d`; the `deb.deps` it ships lists full Chrome's, GTK and CUPS included). Stock Ubuntu 24.04 lacked only `libnss3`; Colab (22.04) lacked ATK, AT-SPI and Xcomposite. `install_browser`'s errors print one ready `apt-get` command for the ones `ldconfig -p` doesn't list, as a `!` notebook cell when root and for a terminal otherwise, since `sudo` in a cell has nowhere to ask for a password. `find_browser`'s error only points Linux users at `with_deps=True` (and everyone else at plain `install_browser()`), so the command lives in one place and the first error stays short. Ubuntu 24.04 renamed some packages with a `t64` suffix, and apt can't map every old name (`libasound2` has two providers), so the command uses the `t64` name wherever `apt-cache pkgnames` knows it. `install_browser(with_deps=True)` runs that same command, opt-in like Playwright's `--with-deps`, because changing system packages unasked would surprise. It installs before downloading, so it fails before the 120 MB, uses `sudo -n` when not root (a notebook can't answer a password prompt, so it fails at once with the command to run by hand), and sets `DEBIAN_FRONTEND=noninteractive`. Anything the table misses still shows in the browser's own stderr. `zipfile` drops the executable bit, so it is restored from each member's mode.
  - On a machine with the Claude desktop app, `%USERPROFILE%\AppData` carries an inherited ACE for the app's AppContainer, and a Chromium installed anywhere under it (our headless shell, Playwright's, a per-user Chrome) crashes every child process, `--no-sandbox` included. The same files run from `Temp` or the home folder. This is the machine's, not notecharts', so there is no workaround in the code.
  - A candidate counts only if it starts headless and renders a test page (checked once per process). An executable can exist and still do nothing: since Edge 158 the WebView2 runtime ships no `msedge.exe`, and EdgeCore's `msedge.exe` is a launcher stub that exits at once with no output. `$NOTECHARTS_BROWSER` is trusted as given. A failed candidate's error keeps its last lines on stderr, and `find_browser`'s error lists every candidate's: a bare "did not start" left a Colab failure undiagnosable. Don't pass `--user-data-dir`: headless Chromium already uses a throwaway profile, and Brave hangs on a brand-new one. Pass `--no-sandbox` only when running as root (Colab, Docker).
- **Widget (`widget.py`):** the ESM is `chart.js` plus a small `render`, so there is still one rendering path. On an update `chart.js` finds the element's existing instance (`getInstanceByDom`) and calls `setOption` with `notMerge`, so `universalTransition` animates from the old options. Each view draws into its own element id, so a widget shown twice works. `clicked` reports `seriesName` only for named series, because ECharts names the rest `series\0<index>`.
- **`to_plain` speed:** it converts a DataFrame or Series column by column, because pandas converts a whole column in C and per-value conversion dominated large charts (100k rows: 2 s). Integer, bool and numpy float columns use `tolist()`; whole-second, timezone-free timestamps are formatted by numpy, which writes the same text as `isoformat()`; everything else goes through `to_plain(column.tolist())`, whose list loop copies plain values without a call (1M strings: 1.7 s value by value, 0.19 s). Polars Series take the same route with polars' own calls (`to_list()`, `dt.to_string`), recognised by `to_list` and `dtype`; nulls already come back as `None`, but a float column can also hold NaN. Plain `str`, `int`, `bool` and `None` values, and finite floats (`v - v == 0`), are copied without a call; the checks use exact types, so numpy scalars still convert. `tests/test_chart.py::test_dataframes_convert_column_by_column_exactly_as_row_by_row` checks the result against `to_dict('records')`, and its polars twin against `to_dicts()`. Polars is native, not through narwhals: narwhals converted polars as fast, but pandas 1.2× slower overall and its timestamps 3× slower, and it is a dependency.
- **Templates** are functions that emit plain, readable options: `dataset` + `encode` where ECharts supports it, plain `data` elsewhere (scatter, because of ECharts-GL; grouped series; radar; boxplot; heatmap).
  - Templates are for what notebook users plot every day (exploratory data analysis, ML, the social sciences, coursework). Add one only when turning a DataFrame into the options is the hard part, such as binning or quartiles. Prefer a keyword on an existing template (`group=`, `stack=`, `horizontal=`) to a new function.
  - Statistics are computed in Python, with no numpy dependency: histogram bins, and quartiles by linear interpolation (numpy's default) with whiskers at 1.5 IQR. The histogram is a `custom` series whose `renderItem` draws each bin edge to edge, because ECharts has no histogram series.
  - The cartesian templates build their dataset rows from `to_plain` columns (`_columns(..., plain=True)`), so `Chart` doesn't convert each `Timestamp` again. Logic that needs the original values, such as `_axis_type` telling dates from strings, reads the column as given.
  - Layout that depends on the data stays in the template: `line` picks a value or time x-axis from its data, and dense lines drop their dots and vertical grid. Single-series charts hide the legend; a chart with no title or legend reclaims the band the theme keeps for it (grid `top`/`bottom`), and one with a `visualMap` keeps room below for it, and heatmaps rotate their column labels only when the longest is wider than its cell (24 hours stay horizontal). A heatmap's sequential scale is the theme's `gradientColor`; only a diverging scale, which depends on the data, is set by the template. It runs from RdBu's ends through the theme's background (`_surface`), so values near zero recede: RdBu's own pale middle was the brightest thing on a dark card.
  - The look lives in the `"notecharts"` theme (`themes.py`), never in template code. A template only adds what a theme can't: the dataset, encodings, axis types, tooltip triggers and toolbox.
  - Data references follow one rule: a column name when `data` is given, else the values themselves. A list means one series per column, and a dict names the series.
  - Shared keywords are declared once, in `Style` (a TypedDict with `Unpack`), so editors autocomplete them.
  - In `options`, a `"series"` dict applies to every series. That's the one rule beyond a plain deep merge.
- **pandas backend (`_pandas.py`)** only translates `df.plot` calls into templates, so it adds no template keywords and no look of its own.
  - pandas passes a third-party backend's `plot` only the keywords the user typed, except that accessors add their own `None` defaults (`df.plot.scatter` sends `s=None, c=None`), so `None` counts as not given. `hist_series`, `hist_frame` and `boxplot_frame` receive every pandas default (`grid=True`, `rot=0`, …), so they drop values equal to the default. Every other keyword raises `TypeError`: a silently ignored `figsize` or `logy` would be a surprise.
  - Defaults follow pandas, not the templates: the index is x, `y` is every numeric column, areas stack, and `bins` is 10.
  - Column names become strings, because the templates read a `str` reference as a column name and anything else as values (`df.pivot` often gives integer columns).
- **Themes** are ECharts theme objects. `"notecharts"` (the `Chart` and template default) and `"notecharts-dark"` come from `_look`: Google Sans, quiet axes, an inverse tooltip, and ten colours of their own, ordered so the first six stay apart under every common colour-vision deficiency (worst pair ΔE 11, Machado 2009 simulation); the dark palette is the same lightened by 0.08. ECharts 6's default palette was out because it includes a dark slate that disappears on dark backgrounds, and sequential palettes (Viridis, Magma) because neighbouring series look alike. Every look keeps value axes at the plot edges (`onZero: false`) so axis lines don't cut through the data. A theme's top-level key applies to the component or series type of that name, and `radar` is read by both the radar component and the radar series. A theme can't pick a component's subtype: ECharts reads `legend.type: 'scroll'` from the option only, so `_chart` sets it on every template's legend. Theme objects don't inherit, so the other looks are built by merging over `_BASE` (the earlier notecharts look, kept so redesigning the default doesn't restyle them), and dark variants through `_dark`, which runs the sequential scale dark to bright so low values recede. A theme can't give a series' shadow that series' colour, so glow stays per series, in options. A theme's `line.areaStyle` turns every line into an area, so fills stay in options too, and a theme's `borderRadius` rounds every corner, including stack seams and the baseline of negative bars, so bar radii stay small (4 px). Every look left-aligns its title, where reading and the source line start, and keeps text at 12 px or more; tests check both. Each look has its own Google Font; `skills/notecharts/references/looks.md` says when to use which.
  - ECharts draws the toolbox, the zoom slider and the gauge in its own blue and dark grey, which clash with most looks and vanish on dark ones. `_furniture` builds all three from a look's colours, and every look merges it, so the `_BASE` looks can't miss them again.
  - A theme merges over ECharts' default position without the clean-up an option gets: an option's `right` drops the default `left`, a theme's doesn't. The toolbox defaults to `left: 'right'`, so the theme's `right: 16` left both set, and ECharts fitted the icons between them, one per row, down into the plot. A look that sets one side sets the opposite one too (`'left': 'auto'`); a test checks it against ECharts 6's defaults for the toolbox, legend and visualMap. The toolbox stays a row in the band above the plot, where it costs no plot width.
  - The toolbox's line-to-bar switch keeps the line series' style, theme values included, so the theme's white ring round line dots outlined every bar and hid thin ones. The cartesian templates' `magicType.option.bar` sets `itemStyle.borderWidth: 0`; the ring stays on lines. Switched bars in academic lose its outline too, which was the smaller cost.
  - A legend chip inherits its series' border: academic's 1 px black bar outline filled its 3 px chips, so every chip was black. Its legend sets `itemStyle.borderWidth: 0`.
  - In looks with the legend on top (editorial, paper, studio), a y-axis name sat 3 px under the legend and read as a second legend row, so they pull axis names to the plot (`nameGap` 8).
  - Paper is monochrome on purpose: there is room between ink and paper for three evenly spaced greys (ΔE 25 or more), so it is for three series and highlights one past that. A hue as its second colour read as the chart's point, and the earlier ladder's mid and light greys (ΔE 21) blurred as scatter points.
  - A sequential scale must change lightness in one direction: studio's stops of equal lightness read as categories.
- **Palettes:**
  - Qualitative palettes (palettable's `type`) hand out their own colours in order, so the catalog points them at their largest variant. Sequential and diverging palettes are sampled evenly, skipping 10% at each end.
  - Output is `#rrggbb`, or `rgba()` when there's alpha. These are CSS forms ECharts parses, and HSV isn't one. Input colours keep their alpha, blended like the channels, and `alpha=` multiplies it, so `gradient([c, c + "00"])` fades to transparent.
  - Adjustments snap colours to 8-bit first. Interpolated greys carry float noise, which would otherwise give them an arbitrary hue once saturated.
  - `PaletteName` must list exactly the catalog's names, and a test checks it.
- **Option types** (`option.pyi`) exist for editor completion and hover docs, never to reject valid options.
  - `scripts/generate_option.py` writes them from the ECharts docs' JSON (`option.json`, `option-gl.json`), cached under `cache_dir()`. Rerun it when the ECharts version changes; to change the stub, change the generator.
  - At runtime `Option` is `dict[str, Any]`, so importing notecharts never loads the 1 MB stub.
  - The docs repeat shared pieces (`itemStyle`, `label`) under every series, 29 MB in all. Classes with identical fields are written once, which keeps the stub near 1 MB, so only a `type` variant's own class carries its docs link.
  - Every class allows extra keys (`extra_items=Any`) for options newer than the stub and extension series. Enums are `Literal[...] | str`, because the docs' option lists are incomplete. Number-or-string values also take dates, `data`/`source` take anything, and `map` takes GeoJSON, as notecharts does.
  - `Chart` and the templates take `Option | dict[str, Any]`: a dict built in a variable first is inferred as a plain dict, which a TypedDict rejects. Annotating a variable as `Option` opts in to value checks.
  - `tests/test_option.py` runs pyright over `tests/typed_options.py`, gallery-style options that must check cleanly, plus one wrong value that must not.

## Development

```powershell
uv sync --group dev
.venv\Scripts\python -m pytest tests
```

Tests need Node ≥ 22 (for `DecompressionStream('deflate-raw')`) for the tests that run `chart.js`, a Chromium-based browser for the export tests, and anywidget (in the dev group) for the widget tests. Each group is skipped when its tool is missing. `run_js(chart, eval=False)` runs `chart.js` as a strict Content Security Policy would. Every bug fix gets a test that fails without the fix.

To build, run `uv build`. The backend is `uv_build`, which packs the source tree as it is. setuptools staged files in `build/` and never deleted stale ones, so a wheel once shipped the deleted `templates/` package beside `templates.py`. `uv_build` needs a static version, so bump it in `pyproject.toml` (`uv version --bump minor`).

## Commits

Format: `[<tag>] <scope>: <one-line description>`, imperative mood, lowercase, no trailing period.

- **tags:** `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `chore`
- **scope:** the area touched, such as `chart`, `codec`, `export`, `palette`, `templates`, `themes`, `packaging`, or `docs`. Use `core` only when a change truly can't be split.
- **Example:** `[fix] codec: keep nested objects out of columnar tables`
- **The description is truly one line.** Add a detail paragraph (`git commit -m "<one line>" -m "<detail>"`) only when it earns its place: the why, a non-obvious behaviour change, or a measured result. Don't restate the diff.
- **Themed commits:** split work into one commit per theme, such as the codec or the templates, when the files separate easily. If one file mixes themes, commit them together rather than splitting hunks. A change's tests go in the same commit.
- **Docs go last, separately:** commit README and AGENTS.md changes in their own commit(s) after the code.
- Commit straight to `main`; this project ships through releases, not branches.
