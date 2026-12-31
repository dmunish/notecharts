# AGENTS.md

## 1. What notecharts is

notecharts renders Apache ECharts in Jupyter, VS Code and Colab. You write ECharts options exactly as the ECharts docs do, as a Python dict, and notecharts does the rest:

- **Data in options:** DataFrames (pandas, polars), numpy arrays, dates and GeoJSON go straight into options.
- **Templates:** `bar`, `line`, `scatter`, `histogram`, `boxplot`, `heatmap`, `pie` and `radar` turn a DataFrame into plain, readable options, with `group=`, `facet=` (small multiples), `stack=` and more.
- **Looks:** nine built-in looks (`light`, `dark`, `editorial`, `academic`, `ink`, `ink-dark`, `studio`, `echarts`, `echarts-dark`), `theme()` to adjust one, and `palette()`/`gradient()` over 185 palettes.
- **Exports:** PNG, JPEG, SVG (fonts embedded), PDF, GIF, MP4, WebP and offline HTML pages, rendered by headless Chromium.
- **Code:** `to_python()` and `to_js()` print a chart as code; `from_js()` turns an ECharts JavaScript example into Python.
- **More:** a pandas plotting backend (`df.plot`), an anywidget with click events, and typo warnings for ECharts keys.

**Goals, in order of how often they decide a change:**

- an API that is thin and unsurprising;
- a carefully designed look: modern, high quality and deliberate in every detail, never a library default left as it came;
- small, clean code;
- fast rendering and small outputs;
- docs good enough that nobody needs to read the code.

## 2. Repo structure

```
notecharts/
  __init__.py        public API; __version__ from installed metadata (pyproject.toml holds it)
  chart.py           Chart, Settings, defaults/set_defaults, Image/Video, _fit_bands, scan
  _html.py           the one-line script with the parts a chart needs, the fragment (<div> + <script>) and the page
  chart.js           everything in the browser: load libraries and fonts, decode, render, export
  _codec.py          payload encoder (columnar tables + deflate + base64)
  _codec.js          its decoder, spliced into chart.js by _html.py
  js.py              JS (raw JavaScript marker), to_plain, script-safe to_json / to_js
  _code.py           Code; one printer for Python and JavaScript literals; from_js
  themes.py          Look, THEMES, look_of, theme()
  templates/
    _data.py         Table: a template's data and what its references mean
    _stats.py        bins, quartiles, nice axis bounds (pure functions)
    _layout.py       style keywords, _chart, facet= (_facet)
    _cartesian.py _scatter.py _distribution.py _heatmap.py _pie.py _radar.py
  _merge.py          deep merge (themes, options=, with_options)
  _pandas.py         pandas plotting backend (entry point pandas_plotting_backends)
  _assets.py         library and Google Fonts URLs; cached copies for exports and offline pages
  _browser.py        find_browser / install_browser, Linux system libraries
  _cdp.py            Browser over the DevTools protocol; the shared, idle-closing instance
  _export.py         render_image, render_video
  _video.py          find_ffmpeg, encode (GIF, MP4, WebP)
  widget.py          Chart.widget(): anywidget around chart.js (optional extra)
  option.py          Option, a plain dict at runtime
  option.pyi         GENERATED types and docs for Option; never edit by hand
  _option_keys.json  GENERATED key index for the typo warnings
  _typos.py          OptionWarning
  palette/           palette/gradient (_palette), colour maths (_color), names (_catalog), browse_palettes (_browser)
skills/notecharts/   agent skill: SKILL.md, references/ (patterns, looks, features, recipes, api), evals/
scripts/             generate_option.py (writes option.pyi, _option_keys.json); sync_docstrings.py; make_gallery.py (assets/gallery/ and assets/logo.svg, from the example notebooks); make_readme.py (assets/readme/); make_cards.py (assets/cards/); make_icons.py (the docs site's logo mark and favicon, from assets/logo.svg); brand.py (the brand's colours); compare_libraries.py (docs/compare/: the same chart in other libraries, for the Features page);
                     payload.py (benchmark: codec vs JSON, deflate, zstd, on tables and other charts) with decode.js
tests/               pytest; conftest's run_js runs a chart's real chart.js in Node
examples/            notebooks for the README gallery; ammonite-logo.ipynb draws its banner
docs/                the docs site (Fumapress on Astro); PLAN.md is its design
  content/docs/      guides as MDX; reference/ is GENERATED from the docstrings, options-reference/ from ECharts' option docs, releases.mdx from GitHub
  components/        React components, engine-neutral (Example, Param, Cards, playground/); landing/ is the landing page's: relief.ts (draws the art), works.ts (what each picture is made of), charts.ts (which charts it shows), landing.ts (tabs, looks, copy buttons)
  styles/            tokens.css (brand.py's colours), components.css (our components), landing.css, mark.svg (GENERATED)
  storyboard/        the scenes of the landing page before this one, as still frames
  compare/           the same chart in matplotlib, Plotly, Altair and pyecharts, and the measured sizes
  examples/          one example per file, <id>.py, each runnable alone; pages include them with <Example id="..." />
  tooling/           generate.py: wheel, reference.py (docstrings -> MDX), snippets.py (runs ```python run blocks), examples.py (runs the example files), showcase.py, options.py (options reference), releases.py, playground.py (bytecode and file list for the playground)
  adapters/fumapress/  the only engine-specific code: MDX component map, Sätteri plugin, colour mapping
  public/nc/charts.js  <nc-chart>: draws a pre-built payload with notecharts' own chart.js
```

## 3. Signatures

Every `None` default means "the default, or what `set_defaults()` set". Literal choices are abbreviated as `...`.

```python
Chart(options, *, theme=None, width=None, height=None, renderer=None, pixel_ratio=None)
  .options                                   # plain dict, edit in place
  .width .height .theme .renderer .pixel_ratio   # settable; checked like constructor arguments
  .with_options(options=None, /, *, theme, width, height, renderer, pixel_ratio) -> Chart   # a copy
  .show()                                    # in the cell, or as a page in the web browser
  .to_html(*, page=False, inline=None) -> str
  .to_image(format='png') -> Image          # png, jpeg, jpg, svg, pdf
  .to_video(format='gif', *, fps=25, duration=None) -> Video   # gif, mp4, webp
  .save(path, format=None, *, fps=None, duration=None)
  .to_python(*, data=False) -> Code
  .to_js() -> Code
  .widget() -> ChartWidget
set_defaults(*, theme, width, height, renderer, pixel_ratio)
theme(base='light', overrides=None, /, *, font=None, colors=None) -> dict
palette(colors, n=None, *, reverse=False, lighten=0.0, saturate=0.0, alpha=1.0) -> list[str]
gradient(colors, *, horizontal=False, reverse=False, lighten=0.0, saturate=0.0, alpha=1.0) -> dict
browse_palettes(palettes=None, *, type=None, n=6, mode='discrete')
from_js(js) -> Code
install_browser(with_deps=False) -> str
JS(js)

# Templates; each ends with the six style keywords:
#   title=None, theme=None, palette=None, width=None, height=None, options=None
bar(data=None, x=None, y=None, *, group=None, stack=False, horizontal=False, facet=None, ...)
line(data=None, x=None, y=None, *, group=None, facet=None, ...)
scatter(data=None, x=None, y=None, *, group=None, facet=None, z=None, ...)
histogram(data=None, x=None, *, bins=20, group=None, normalize=False, facet=None, ...)
boxplot(data=None, x=None, y=None, *, facet=None, ...)
heatmap(data=None, x=None, y=None, *, value=None, ...)
pie(data=None, names=None, values=None, *, ...)
radar(data=None, *, axes=None, names=None, values=None, max=None, ...)
```

Internals worth knowing:

```python
Chart._bundle(export=None, source=None) -> (config, payload, parts)   # every output starts here
_fit_bands(options, look) -> options    # chart.py: title/legend bands, applied on every draw
scan(options, theme) -> Scan            # chart.py: one pass that lifts maps, finds fonts, GL and the script's parts
Settings.replace(**given)               # frozen; None is ignored
_codec.compress(tree) -> (str, parts of the decoder);  _codec.pack(tree) -> (bytes, parts), before deflate
_html.script(parts) -> str;  _html.fragment(config, payload, parts, width, height) -> str;  _html.page(fragment) -> str
_export.render_image(page) -> bytes;  render_pdf(image, width, height) -> bytes;  _export.render_video(page, fps, duration) -> list[bytes]
_cdp.with_browser(find, task);  _video.encode(format, fps, record) -> bytes
_assets.library_urls(names, source);  font_stylesheet(families, source);  embed_fonts(svg, families)
Table(data).columns(refs, plain=False)  # templates/_data.py
_chart(base, n_colors, style) -> Chart;  _facet(build, table, facet, style, drawn, ...)
look_of(theme) -> Look                  # bands, surface and colours of any theme; Look.bands(title, subtitle, legend)
```

## 4. Pipelines

### Drawing

1. `Chart(options)` copies the options with `to_plain`: DataFrames become row objects, arrays lists, dates ISO strings, and NaN/NaT/`pd.NA` `None`.
2. `chart.options` stays editable, and so do the settings. Every draw runs `_fit_bands`, then `scan`, on the options as they are then.
3. `_bundle()` returns the two arguments of `chart.js`'s function, and the parts of it the chart needs:
   - `config`: element id, library URLs, fonts, renderer, pixel ratio, export mode;
   - `payload`: `{options, maps, theme}`, compressed;
   - parts: names from the `// only a b` … `// end` lines in `chart.js` and `_codec.js`. `_html.script` leaves out the rest. The widget and the docs site, which draw any chart, take them all.
4. In the browser, `chart.js`:
   - loads fonts, ECharts, and ECharts-GL only when used, each once per page;
   - decodes the payload;
   - waits for the fonts, registers the maps, and renders with the theme;
   - gives the chart its text alternative (`describe`, as ECharts' `aria.label.description`, unless the options set `aria`);
   - picks black or white for a label inside a mark, and fits what depends on the width (`fitter`): a long title wraps before the toolbox and moves the plot down, category names wrap or slant instead of being dropped, and numbers along the bottom that would touch are thinned evenly (`spaceTicks`), and a pie shrinks so its labels fit beside it;
   - resizes with its container and shows any error in the chart's place.

Libraries and fonts come from one of three sources (`_assets.Source`):

- the CDN and Google, in notebooks and the pages `show()` opens;
- cached `file://` copies, for exports;
- `data:` URLs, for pages (`to_html(page=True)`, `save("x.html")`) and `NOTECHARTS_OFFLINE`.

### Compression (`_codec.py` ↔ `_codec.js`)

The two sides must agree on shape and constants; `tests/test_chart.py::test_options_reach_echarts_unchanged` guards it.

- **Tables:** `data`, `source`, `links`, `edges` and `nodes` are packed into columns when they have ≥ 4 rows, all alike, and a column that is all numbers or all strings. Any other column is JSON text beside the packed ones. Everything else stays JSON.
- **Maps:** the points of all lines in the maps are one table, the last. Each geometry's `coordinates` keep only their first point's position in it and the number of points in each line. Lone points, points with a height and ECharts' encoded maps stay as they are.
- **Nulls** are stored as a list of positions.
- **Timestamps:** ISO timestamps of one shape are delta-coded as days, seconds or microseconds. The decoder must rebuild the identical text, because ECharts reads a zone-less timestamp as local time. A zero fraction, hour 24 or an impossible date keeps the column as strings.
- **Limits:** integers stay below 2**51, so zigzagged deltas stay JS-safe.
- **Header:** its length is in UTF-8 bytes.
- **Text:** a flag byte says JSON or JS (`JS` values present).
- **Output:** deflate level 4, then base64.
- **Speed:** comes from C in the standard library, never Python loops: digit translation to check shapes, `fromisoformat`, `map` with `operator`.

### Image export

1. `to_image` builds the fragment in export mode, inside the same page `save` writes.
2. `_export.render_image` opens it in a tab of the shared headless browser (`_cdp`).
   - The page is served from memory at a fixed `file://` URL.
   - Every `file://` request is intercepted and answered by Python from the asset cache. Snap and Flatpak browsers can't see temp folders.
3. Animation is off. The page clock is stopped and stepped through five frames, then the image or the error is read from the DOM.
4. Format rules:
   - PNG and JPEG need the canvas renderer.
   - SVG gets its fonts' `@font-face` rules for the glyphs it uses (`embed_fonts`).
   - PDF is the SVG printed by the same browser on a page of its size (`render_pdf`), so `chart.js` knows nothing of it. A chart that uses GL goes in as a PNG at 4 pixels to one.
5. The browser closes after `_IDLE_SECONDS` without an export. A dead one is replaced once per export.

### Video export

1. In video mode, `chart.js` replaces `requestAnimationFrame`, `Date`, `performance.now` and `setTimeout` before ECharts loads.
2. `__notechartsFrame(ms)` advances that clock. A frame depends on its time alone, so every run gives the same file.
3. A PNG is captured only if ECharts fired `rendered` since the last frame; otherwise the last one repeats.
4. The chart has finished when all of these hold:
   - a frame drew nothing;
   - zrender's animation is finished;
   - a timeline has reached its last period.

   Endless motion stops at `_LONGEST_SECONDS` with an error asking for `duration`.
5. `_video.encode` pipes the PNGs to ffmpeg once recording ends. `find_ffmpeg` picks the first ffmpeg on `PATH` or from `imageio-ffmpeg` whose `-encoders` lists the encoder:
   - GIF: two passes with one palette;
   - WebP: lossless at `compression_level` 2.

### Browser discovery and install

`find_browser` tries, in order:

1. `$NOTECHARTS_BROWSER`, trusted as given;
2. the headless shell `install_browser()` downloaded;
3. `PATH`;
4. known install locations, newest first: WebView2 first on Windows, mainstream browsers before Vivaldi and Opera.

A candidate counts only if it starts headless and renders a test page, checked once per process. When none works, the error lists every candidate's last stderr lines.

`install_browser()`:

- downloads the latest stable Chrome headless shell from Chrome for Testing into `cache_dir()`;
- on Linux, prints one `apt-get` command for missing libraries (`_SHELL_LIBRARIES`), or runs it with `with_deps=True`;
- restores the executable bit that `zipfile` drops.

### Templates

- **Pipeline:** data → `Table` → plain options → `_chart`, which merges `options=`. In `options=`, a `"series"` dict applies to every series; that is the only rule beyond a deep merge.
- **Output:** `dataset` + `encode` where ECharts supports it; plain `data` for scatter, grouped series, pie (whose `{c}` would be the whole row), radar, boxplot and heatmap.
- **Data references:**
  - a column name when `data` is given, else the values themselves;
  - any single value is a name, a tuple or list is several columns, a dict names the series;
  - one-dimensional `data` is the values;
  - what a chart draws against defaults to the pandas index, else 0, 1, 2, ….
- **Layout that depends on the data** stays in the template: the axis type, dense lines dropping their dots, rotating heatmap labels, hiding a single series' legend.
- **Layout that is the same for every chart** is `_fit_bands`, applied on every draw.
- **Statistics** are pure Python with no numpy: linear-interpolated quartiles, 1.5 IQR whiskers, shared bin edges across groups.
- **`facet=`** puts one grid per cell of an ECharts 6 `matrix`. The panels share their axes (`_nice`) and every panel keeps its y labels.

### Themes

- **Construction:** each look is a frozen `Look` (design values plus the bands around the plot). `Look.theme()` builds the ECharts theme object, and `THEMES` holds them.
- **Reading a look:** templates read bands and surface through `look_of`, never out of the dict.
- **Defaults:** older looks merge their `overrides` over `_BASE`. Dark variants go through `_dark`.
- **Furniture:** `_furniture` styles the toolbox, zoom slider and gauge in every look.
- **`theme()`** returns a deep copy with fonts replaced, colours resampled and overrides merged in.

### Code and checks

- **One printer:** `_code.py` writes both Python and JavaScript. A value goes on one line when it fits in 96 characters.
- **`to_python`:**
  - shortens tables to three rows unless `data=True`;
  - writes only settings that differ from the built-in defaults.
- **`to_js`:** writes the fitted grid, lifts maps into `registerMap`, and registers the look as `"notecharts"`.
- **`from_js`:**
  - runs the JavaScript in the export browser with ECharts stubbed, under a CSP that allows only `file:` and `data:`;
  - keeps the first `setOption`, else `option`.
- **Typo warnings:** `Chart` walks options (never `data`/`source`) against `_option_keys.json`. It warns on near misses (other case, or `difflib` ≥ 0.8) and never rejects an unknown key.
- **Option types:** `option.pyi` exists for completion and hover docs only.
  - It is generated by `scripts/generate_option.py`; rerun the script when ECharts' version changes.
  - Classes allow extra keys, and enums are `Literal[...] | str`.

### Widget

- **One rendering path:** the ESM is `chart.js` plus a `render` that sends `_bundle()`.
- **Updates:** call `setOption` with `notMerge` on the existing instance, so `universalTransition` animates.
- **Clicks:** a hidden `_clicks` counter fires `on_click`, so a repeat click on the same item counts.
- **Scope:** no layouts, linked charts or callback framework.

## 5. Commits

- **Format:** `[<tag>] <scope>: <one-line description>`, imperative, lowercase, no trailing period.
  - **Tags:** `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `chore`.
  - **Scope:** the area touched (`chart`, `codec`, `export`, `palette`, `templates`, `themes`, `packaging`, `docs`). Use `core` only when a change can't be split.
  - **Example:** `[fix] codec: keep nested objects out of columnar tables`
- **Detail paragraph:** add one (`-m "<detail>"`) only for the why, a non-obvious behaviour change or a measured result. Never restate the diff.
- **One commit per theme:** everything a change touches goes in its commit: code, tests, docstrings, README, AGENTS.md and the skill. No commit leaves code and docs disagreeing. Split themes when the files separate; when one file mixes themes, commit them together rather than splitting hunks. Docs that describe no single change get a `[docs]` commit.
- **No co-authors:** no `Co-Authored-By` trailers or "Generated with" lines. Commits list only the team.
- **Straight to `dev`:** development is committed to `dev`, without feature branches. `main` holds the last release: it moves to `dev` when one is made.

## 6. How code is written here

### Principles

- **A superset of ECharts:** examples from the ECharts docs and gallery must work unchanged. Options written here needn't paste back into JavaScript.
  - Mirror ECharts' option schema exactly. Never rename keys, reshape values, or resolve a value by where it sits.
  - Python values stand in for JSON only when **recognised by their type**: DataFrames, arrays, dates, GeoJSON and `__geo_interface__`.
  - JavaScript runtime mechanics become Python idioms: no `registerMap`, and themes go to `theme=`.
  - Beyond that, Python adds helpers that return plain values, and `JS`, the one marker object.
- **Minimal code:** a few clear lines and the standard library over helpers. Delete dead code.
- **One source of truth:** versions, CDN URLs, codec constants, style tokens and sizes each live in one place.
- **No special cases:** fix the abstraction instead of working around it. If a workaround is unavoidable, record why in History.
- **Never mutate user input:** work on the `to_plain` copy.
- **Lossless or untouched:** an optimisation reproduces the data exactly or leaves it alone.
- **One rendering path:** notebook, widget and every export run the same `chart.js`.
- **Consistent API:**
  - snake_case names, and `Literal` choices written out in signatures;
  - every template accepts data the same way;
  - positional arguments only for `data` and what every call has (`x`, `y`; `names`, `values`).
- **Templates stay few:** add one only when turning a DataFrame into options is the hard part. Prefer a keyword on an existing one. Never aggregate silently: raise and show the `groupby`.
- **Design is a feature:** every chart should look designed, not defaulted. Each look decides its type, colour, spacing, axes and furniture (toolbox, zoom, tooltips) on purpose. A new component or template isn't done until it looks right in every look, light and dark, checked by rendering it.
- **Looks live in themes,** never in template code. A template adds only what a theme can't: dataset, encodings, axis types, tooltip triggers, toolbox.
- **Form before theme:** the skill teaches changing a chart's form, not recolouring a dashboard. Keep the recipes varied.

### Performance

- **Measure before and after,** on real data, and record the numbers in History.
- **Keep work in C:** pandas converts whole columns, `tolist()`, `fromisoformat`, `map`/`operator`. Avoid per-value Python calls on data.
- **Watch output size:** every chart's output carries its own script and payload, so bytes matter.
  - `chart.js` and `_codec.js` go out as one line, so they need a semicolon after every statement, no end-of-line comments and no multi-line strings.
  - The theme rides in the compressed payload.

### Safety invariants

- **Script safety:** everything written into a `<script>` goes through `to_json`/`to_js`, which escape `<`, `>` and `&`.
- **No eval without `JS`:** a payload without `JS` is read with `JSON.parse`, so it works under a strict CSP. One with `JS` is evaluated with `new Function`.
- **No templating:** data is never substituted as text. The one splice is `_codec.js` into `chart.js`.
- **No network in exports:** libraries and fonts come from the cache. A missing one raises `OSError` naming the cache folder.

### Docstrings

Docstrings are the reference: `?`, Shift-Tab, `help()` and Pylance hovers show them; `.pyi` stubs aren't shown.

- **Style:** Google style (`Args:`, `Returns:`, …) in plain text, with code between ` ``` ` lines. No other backticks, emphasis or tables. Lists are `- ` lines only, allowed values included. Short sentences, one idea each.
- **Width:** wrapped by hand at 80 columns.
- **Content:**
  - a one-line summary that starts with a verb and names the result;
  - in a long docstring, the plainest call right under the summary, in a ` ```python ` block, so the first screen is enough to use it;
  - a paragraph only for what users wouldn't guess, such as bar() never aggregating; nothing that is true of every chart;
  - each parameter's meaning, default and why, visible effect, and what it interacts with. The first line is a whole sentence that is enough while typing a call, and a list of choices comes last;
  - Returns, and Raises for errors users hit;
  - Examples from the plainest call up, on tiny inline data, a few lines each. A caption's words up to its first comma name the example's tab on the docs site;
  - See Also: the siblings, a `- ` bullet each, with when to use it instead.
  - a last line before the first section, "Guide: " and the URL of the docs site's guide (and section) for it. The reference page turns it into a site link; `tests/test_site.py` checks the guide and section exist.
- **Layout for hovers:** what VS Code shows is Markdown made by Pylance (Pyright in other editors), and `tests/test_docstrings.py` holds each rule it needs:
  - An indented call outside a ` ``` ` block made Pylance give up on the whole docstring: no headings, no bold names, parameters run together.
  - While a call is typed, only the first line of a parameter shows. It is the first line anywhere that has its name and `: ` or ` (`, so prose such as "follows the data: dates" is taken for `data`.
  - A blank line goes between parameters. Pyright runs everything after a list together until the next one.
  - Text after a list joins its last bullet.
  - Pylance leaves out a See Also whose entries aren't bullets, and lists Attributes after Raises as errors.
- **Order:** keywords by how often they're used. A template's own come first, then the six shared ones in one order: `title`, `theme`, `palette`, `width`, `height`, `options`. Args follow the signature.
- **Looks** are described by how they look, from renders, not by their fonts. Every entry that takes a look lists them all.
- **Shared parameters** are written once and copied by `scripts/sync_docstrings.py`; `tests/test_docstrings.py` fails on drift and runs every example.
- **Notebook-friendly signatures:**
  - No `from __future__ import annotations` in modules with public signatures, because notebooks print `inspect.signature`.
  - No `**kwargs: Unpack[...]`: Jupyter completes none of its keywords.

### The skill

- **It follows the API:** a public API or default change updates `skills/notecharts` in the same commit.
- **Each rule is stated once,** in SKILL.md's Rules and "Before you show it". References link there. A rule code can check gets a check in `RULES` (`tests/test_skill.py`).
- **Colours:** patterns take every colour from the six roles in looks.md (`ACCENT`, `ACCENT2`, `GREY`, `DOWN`, `INK`, `MUTED`).

### Where knowledge goes

- **The code,** when it can say it: a clear name or a smaller function beats any note.
- **A comment,** only for why a line is the way it is, where a reader would otherwise "fix" it. Never what the code does. Rare.
- **This file,** for:
  - structure, pipelines and rules that span files;
  - decisions and measurements a future change must not undo (History).
  Keep each entry to the fact and its reason.
- **Nowhere,** for the obvious: what a reader sees in a minute of reading the code, or what git history already records.
- **Docstrings,** for what users need. **The skill,** for how to make good charts.
- **The docs site,** for the jobs readers have, written as below. Its reference is the docstrings, generated. A guide says in one clause what a parameter does for its task and links to it; the full meaning stays in the docstring. Saying a thing again on another kind of page, for a reader at another moment, is not the duplication this section guards against.

### The docs site

- **Teach, don't sell.** Every page tells the reader how to do something. Only the landing page may sell, and what it claims has its number or its code beside it.
- **Four kinds of page,** each with one job:
  - **Quickstart:** one dataset, from `read_csv` to a saved file. The finished chart comes first; every step changes that same chart; it ends with what the reader should now have.
  - **Guide:** a job, such as comparing groups or saving an image. Its title is a verb phrase and its description the outcome. It runs in this order:
    - the finished chart;
    - the choice between ways of doing it, when there is one, with a table of trade-offs;
    - what to have before starting, data shown as a table;
    - numbered steps with imperative headings, each building on the last;
    - "Check your chart": what the reader should see, and what to do when they don't;
    - optional steps, then the next jobs.
  - **Concept:** how something works: the order things happen in, what is automatic, what can be changed.
  - **Reference:** the docstrings, generated, terse.
- **Sentences:**
  - The reader is the subject, in the second person and the imperative: "Set `stack=True` to show each month's total", not "`stack=True` piles the series".
  - Every action has its purpose.
  - Give a reason wherever a reader might do otherwise.
  - State limits where they bite.
  - Numbers over adjectives.
- **No words about ourselves:** designed, finished, beautiful, powerful, seamless, effortless, simply, just. Say what happens instead. Looks are described by what you see.
- **One cast of datasets,** loaded from vega-datasets on jsDelivr (BSD-3-Clause), so readers learn each table once:
  - `seattle-weather.csv`: time and spread;
  - `iowa-electricity.csv`: groups, stacks and parts of a whole;
  - `penguins.json`: relationships;
  - `global-temp.csv`: one long series.

  A toy DataFrame is for a point the cast can't make, such as a repeated category.
- **Navigation uses the reader's words:** a job ("Save as an image") or a chart's name ("Bar charts"), never a module ("Exporting", "Templates"). A page's sidebar label, title and URL words agree.

### The docs site's design

Black on white, one blue, square and flush left, after the Swiss International Style. `docs/brand-book.html` shows every rule drawn; `tests/test_site.py` checks the colours, sizes, weights, corners and shadows.

- **Type:**
  - Google Sans at 400 and 700; Google Sans Code only for code and literal values;
  - 16 px for anything read as a sentence, 20 (lead, h3), 28 (h2), 48 (a page's title; 36 on phones), and poster sizes of 40–152 on covers only;
  - 14 px only for code, table cells, navigation and the labels of small controls, never for a sentence; nothing under it. Text that seems to want to be small is usually text to cut;
  - no subtitles: a heading, button, field or picture has no smaller line explaining it. Put the words in the heading or label, or in the paragraph after it, or leave them out. The one exception is a page's lead, at 20 px in the text colour;
  - from 28 px up set tight: letter spacing −2 to −4 %, and at 48 px a line height of 1;
  - flush left, sentence case; no eyebrows, all-caps or spaced-out labels, no italics for emphasis;
  - prose at 60–75 characters a line.
- **Colour:** only `scripts/brand.py`'s, through `tokens.css`.
  - Blue is the site speaking: "you are here" and "press this". The current page, section and heading, the main button, focus, and links on light.
  - Teal is the reader's mark: a chosen tab, chip or toggle is bold with a 3 px teal line under it, and selected text is near black on solid teal, the only solid teal on a docs page. It is never the colour of text. On covers it is large, on blue or near black.
  - One meaning, one colour. One solid blue control in a group, and nothing chosen may be louder than it: on near black teal is 13.4:1 and blue 3.3:1. Before adding either, try weight, size or space.
  - Text is the text colour, leads and navigation too; muted grey is for types and the labels of small controls, not for making a sentence quieter.
  - Links are blue with a 2 px blue underline. On dark they are white with a teal one, because the blue there is 3.3:1.
  - Code has VS Code's default colours, Light+ and Dark+, on our grey: readers know them. They stay inside code.
  - No red: an error is told by its words and a 2 px rule.
- **Space, then a line, then a fill:**
  - spacing from 4, 8, 16, 24, 48, 80, 112 px;
  - a 1 px line separates; a 2 px one in the text colour starts a new block;
  - one fill, a slight grey (`--nc-tint`), for code and hovered rows; no other greys;
  - outlines are for buttons and fields. A chart has no box: it sits on the paper with a thin line under it.
- **Corners are square,** and there are no shadows. Only charts and patterns have circles.
- **Components:**
  - one filled button a view, blue with bold white text; the others are outlined. Hover inverts them;
  - callouts are a 2 px rule and a bold one-word label, without a fill or an icon;
  - icons only where they act (copy, search, theme, menu, external link);
  - no badges except "New in", no emoji, no icon-title-blurb grids;
  - labels are verbs or destinations, never "Learn more".
- **Covers** (the landing page, section openers, link previews) may use the brand's patterns: points, lines, bars, rings, cells, beams.
  - On the landing page a picture is art or a chart, never both. Art has no data, axes or code: solid pieces in flat colour, one hard light, cropped by the page, clear of the words. A chart is live and complete, near its code, with nothing decorative beside it.
  - They may be lit by gradients, in the brand's ramp only (near black, blue, teal, white) and with a fine still grain.
  - Motion comes from scrolling and the pointer; without either, one slow drift a view. Under reduced motion everything is still and nothing is pinned.
- **Charts and motion elsewhere:**
  - charts are the only pictures, each with its code;
  - one chart height per context, and thumbnails hide axis labels rather than shrink them;
  - no motion but the charts' own; hover and focus changes at 150 ms or less.
- **The logo** is one colour on blue, white or near black, with half the shell's height clear around it: the shell alone from 16 px, with the name from 24 px high.
- **Done** means it uses only `tokens.css` values or the matching Tailwind steps (`text-sm`, `text-base`, `text-xl`, `text-2xl`), and has been looked at in light and dark, on a phone and on a wide screen, with a visible focus ring.

## 7. Development

```powershell
uv sync --group dev --inexact
.venv\Scripts\python -m pytest tests
```

- **`--inexact` always,** with `uv sync`/`uv add`: the venv holds hand-installed packages that a plain sync would strip.
- **Docs site:** in `docs/`, `bun install`, then `bun run dev`. `bun run gen` rebuilds the reference, runs every ` ```python run ` block (a failing guide block fails it) and builds what the playground starts from, wheel, precompiled bytecode and snapshot (uv fetches CPython 3.14 for it); `build` runs it first. `.github/workflows/docs.yaml` runs on every push to `main` or `dev` and deploys both to one GitHub Pages site: `main`'s docs at `https://dmunish.github.io/notecharts/`, `dev`'s at `/notecharts/dev/`. While `main` has no `docs/`, the root and every missing page show `.github/pages/unreleased.html`, which links to `dev`'s. `DOCS_BASE` sets the path a build is served under.
- **Tools:** Node ≥ 22 (`DecompressionStream('deflate-raw')`) for the tests' `run_js`, Bun for the docs site, a Chromium-based browser and anywidget. The tests that need a missing tool are skipped.
- **Default run (~1 min):** skips `slow` tests.
  - Run `-m slow` or `-m ""` after changing the skill, `option.pyi`, `_browser.py`, `_cdp.py`, `_export.py` or `_video.py`, and before a release.
  - A new test is slow only if it needs a browser or tool and another test already covers its area. One real export per feature stays in the default run.
- **Bug fixes:** every bug fix gets a test that fails without it.
- **Test helpers:**
  - `run_js(chart, eval=False)` runs `chart.js` under a strict CSP.
  - `OptionWarning` is an error in tests.
- **Build:** `uv build` (backend `uv_build`). Bump the version in `pyproject.toml` with `uv version --bump minor`.
- **CI:** `.github/workflows/tests.yaml` runs the default tests on Python 3.10 and 3.14 on every push to `main` or `dev`. Publishing a GitHub release runs them again, then `publish.yaml` builds and uploads through PyPI trusted publishing (environment `pypi`), with no token stored.
- **Python floor:** 3.10, because public signatures use `X | None` without `from __future__ import annotations`. Raise it only for a feature worth the users it drops.

## 8. History

Decisions and measurements that the code doesn't show. Read before undoing something that looks odd.

### Chart model

- **Mutable charts:** charts were briefly immutable so that a layout step could rerun after every merge. That was undone because `chart.width = 600` and editing `chart.options` are what notebook users try first, and a shown chart is static HTML anyway.
- **Bands fitted at draw time:** a per-template layout step came first. It split the options into stored and drawn ones, so `Chart(chart.options)` drew another chart. `_fit_bands` on every draw replaced both.
  - Decided before the merge, a title added later overlapped the plot.
  - A grid's own `top`/`bottom` stays, and a list of grids is left alone.
  - The bands hold a one-line title. How many lines a long one takes depends on the drawn width, so `fitter` adds theirs in the browser, to every top the options leave out or that equals the band (`config.bands`).
- **Bands sized row by row:** a look's top band was one number, sized for a subtitle and a legend. A one-line title left 35–55 px empty above a top legend, a single series left the legend's row empty, and without a title a top legend sat on the plot. A look now gives each row's height (`head`, `title`, `subtitle`, `legend`, `axis`, `foot`), and `_fit_bands` stacks the rows a chart shows, moving a top legend too. Academic contains its axis names in the grid (`outerBoundsContain: 'all'`) instead of keeping 72 px and 84 px bands for names most charts don't have.
- **Zoom slider band:** a horizontal `dataZoom` slider sat on the x axis' labels. `_fit_bands` adds 40 px to the bottom band for one, and in looks whose legend is below, lifts the slider above the legend.
- **Fitted in the browser:** ECharts cuts a long title off at the edge and drops category names that don't fit, so 3 of 5 bars had one at 700 px. Wrapping needs the width a chart is drawn at, which Python doesn't know (`"100%"`, a phone), so `fitter` in `chart.js` does it, again on every resize. It writes into the merged options between a lazy `setOption` and the drawing one, because a second `setOption` after drawing would cut the entry animation. No option is added in Python: a formatter would need `JS`, which a strict CSP refuses. Names that all have digits (dates, years) keep ECharts' even gaps rather than slant. Numbers that would touch lose every 2nd, 4th, 5th or 10th tick in a layout step of its own, since ECharts knows the ticks only then. It filters `scale.getTicks`: a smaller `splitNumber` would lengthen the axis (0–30,000 to 0–40,000), and the extent is cached by then. 
- **Fitted after zrender resizes:** `fit()` reads the width off zrender, which `chart.resize()` updates only as it draws, so every resize fitted the title to the width before it. A chart hidden by a tab came back with a title of 17 lines.
- **Line height of wrapped text:** ECharts takes it from the width of a Chinese character, so on a machine whose fonts have none (GitHub's Linux runners) a wrapped title, category name or pie label overlapped itself. `space` in `chart.js` sets it to the font size, which is what the character measures where a font has it.
- **Only the parts a chart needs:** fitting, descriptions and label colours took a 3-bar chart from 12.3 to 21.2 KB, and most charts used little of it. A script of parts makes it 10.7 KB, with 5.8 KB the least: export code, decoders and each fitting step go only where the options call for them. `_parts` in `chart.py` decides, and takes a part when it can't tell, since one too few draws another chart. 122 charts (every example and recipe, each template in three looks and widths) came out byte for byte the same as with the whole script. A new step in `chart.js` goes between `// only` and `// end`, with its rule in `_parts`. Charts change ECharts itself for black-or-white labels and number spacing, so each does it once a page for itself: the first chart may lack a part that a later one has.
- **Pies in the plot's band:** looks centred pies on the canvas, a little low, so a donut's outside labels ran into a legend below or off the bottom edge. A look's `pie` now holds the grid's `top`/`bottom` and `radius: 75%` of that box, and `_fit_pies` gives back a missing title's or legend's band. A pie that states `center` gets `top`/`bottom` 0: ECharts' examples centre a label on the canvas over it.
- **Pies without a legend:** labels name the slices, so one that is cut ("Fo…" at 375 px) or hidden leaves its slice nameless. `fitPie` shrinks the pie, down to 30 % of the width, until each label fits on one line, or else its longest word does. Only then does it wrap them: ECharts breaks a line by the sum of its characters' widths, without kerning, so "Waste 1%" broke though it fitted, and the taller label pushed others out.
- **Fixed default size:** charts default to 700 × 500 px, not `"100%"`. A `"100%"` chart exported at the headless page's width (738 px once), and switching between a template and `Chart` changed the width.
- **`set_defaults` scope:** it holds only drawing settings, never bins or axis types, so a cell means the same in any notebook. Signatures show `None` because a literal default would lie after `set_defaults`. `pixel_ratio="auto"` exists because `None` already means "default".
- **`with_options` copies:** a chart already shown never changes under its output. It checks only the keys it merges in, so a typo doesn't warn twice.
- **`show()` leaves its page behind:** outside a notebook it writes a page to the system's temporary folder and never deletes it, since a script can end before the browser has read it. The page loads ECharts from the CDN, as a notebook does, so the ones left are about 12 KB plus the data, not the 1.5–3.5 MB of a saved page. A shell with a `kernel` counts as a notebook: Jupyter's, VS Code's and Colab's have one, the IPython terminal's doesn't. No browser is a warning, not an error, so a script on a server still finishes. Chromium and Firefox from Snap can't read the folder; the troubleshooting guide says to save the page instead.
- **Maps lifted at draw time:** maps are lifted in `scan` on each draw, not at construction. Lifted at construction, `Chart(chart.options)` held only the map's name and drew nothing.
  - Lifting skips `data`/`source`.
  - `scan` doesn't enter a lifted map, so a feature's own `type` or `fontFamily` doesn't count.
  - SVG maps can't be recognised by type, so they're unsupported.

- **Descriptions written here:** ECharts' own `aria` text reads its table out as stored: a category's position, a stack's internal columns, milliseconds, `NaN`, `{n|…}` markup. Its `aria.label` templates can only drop the values, not mend them, so `describe` writes the text (1.8 KB a chart): each value up to ten, then the count and ranges, which say more than the first ten of 1,461 days. An `aria.label` in the options turns it off.

### Payload and output size

- **Codec numbers:**
  - 100k timestamps: 4.6 MB as JSON, 170 KB encoded;
  - 20k-point scatter: 845 KB as JSON, 401 KB encoded, for the same decode time;
  - GeoJSON: Hong Kong 590 KB as JSON, 137 KB deflated, 49 KB with its points packed; US states 94, 43 and 22 KB;
  - real tables (`scripts/payload.py`), against JSON: 10–50× smaller where they are dates and numbers, 16× for 336,776 NYC flights (106 → 6.8 MB), 3× for airports, which have much text;
  - other shapes, against JSON: 13× for a 3D surface's rows, 9× for flat arrays, 23× for a network of 88,234 links, 3× for facets, 2.4× for full-precision noise;
  - one boolean or mixed column once kept its whole table as JSON: Seattle weather with one went 25.2 → 10.2 KB, NYC weather 815 → 210 KB;
  - up to 15 decimals are packed as integers. At 6, coordinates with 8 went out as float64: airports were larger (163 KB) than deflate alone (153), and are now 139 KB. Trying more decimals took their encoding from 67 to 117 ms.
- **Rejected compression:**
  - zstd came out no smaller and needed a C extension plus fzstd;
  - plain JSON with any compressor was 1.3–4× larger on tables;
  - Z85 needed escaping and ran in Python;
  - a column kind for booleans saved 1–4% over JSON text;
  - float64 with its bytes regrouped took 7% off noise but made NYC weather 206 → 313 KB, since repeated values no longer matched.
- **Timestamp speed:** a regex over a column took 150 ms per 100k values, and formatting each value 0.4 s. After the C-path rewrite, encoding 100k timestamps went 1.1 → 0.45 s and decoding 345 → 55 ms. `chart.js` formats dates with civil-from-days integer maths (4× faster than `toISOString`).
- **One-line script:** with compact JSON it took a 3-bar chart's `.ipynb` from 26 to 16.5 KB; each newline costs ~13 bytes in a notebook. A renaming minifier was rejected: about 2.5 KB more per chart, a build step, and unreadable stack traces.
- **Theme in the payload:** a 3-bar fragment went 15704 → 12223 bytes in light, with similar savings (2.5–3.5 KB) in every notecharts look.
- **Fonts for exports:** woff2 is requested with a browser User-Agent; Google sends TTF, 9× larger, otherwise. Faces sharing a file are merged. A saved ink page went 4.9 → 1.9 MB. An SVG embeds only the faces and `unicode-range` subsets it uses: 45 KB against 1.5 MB.
- **`to_plain`:** it converts column by column, and copies rows of plain values in C (`_plain_rows`), because per-value conversion of 100k rows took 2 s, and 1M strings went 1.7 → 0.19 s. Polars is supported natively: narwhals made pandas 1.2× slower and timestamps 3× slower.

### Exports

- **Shared browser:** reusing one browser took exports from 2.0 to 0.7 s (2D) and from 2.4 to 1.1 s (3D) on Windows. An inline page (libraries as `data:`) took 8 s per export.
- **Five stepped frames:** ECharts-GL draws on later frames and loads label textures asynchronously.
  - `finished` fires before GL draws.
  - One second of virtual time missed GL's second frame in one export of ten.
  - `autoRotate` kept the virtual budget busy until it timed out.
- **WebGL without a GPU:** Chromium no longer falls back to SwiftShader, its software WebGL, unless `--enable-unsafe-swiftshader` is passed. Without it, 3D exports failed on Linux machines with no GPU (CI) with "Cannot read properties of undefined (reading 'indexOf')", since ECharts-GL carries on without a context. Windows hid this behind Direct3D's software renderer.
- **One rendering path:** server-side rendering in a JS engine was rejected; it can't do 3D and only estimates font metrics.
- **No `ResizeObserver` in video:** its first callback ended the entry animation before frame one.
- **Frames as PNG:** 18 ms each at 740 × 500, about 20 KB.
  - JPEG re-encodes artifacts; WebP took 73 ms; raw pixels are 75× larger.
  - Frames stay in memory: ffmpeg's numbered files added 2.4 s to 136 frames, against 0.9 s piped.
  - A transparent background is filled white, since MP4 has no alpha.
- **GIF palettes:** a palette per frame was 901 KB and 6.9 s, against 261 KB and 2.0 s for one shared palette. A single pass kept every frame in memory.
- **Timeline videos:** a timeline plays with `loop: false`, because bar races animate for the whole `playInterval`.
- **ffmpeg source:** `imageio-ffmpeg` won over PyAV, which would be a second encoding path. Browsers come from `install_browser()`: Chromium has no official PyPI build and needs security updates.
- **PDF fonts:** Chrome embeds Google's variable fonts as Type 3 glyphs: vector and selectable, but some journals ask for TrueType or Type 1. A look with an installed font (`echarts`) embeds TrueType.
- **Browser quirks:**
  - Don't pass `--user-data-dir` (Brave hangs on a new profile). Use `--no-sandbox` only as root.
  - Since Edge 158, WebView2 ships no `msedge.exe`, and EdgeCore's is a stub, hence the test render.
  - Under `%USERPROFILE%\AppData` on machines with the Claude desktop app, an inherited AppContainer ACE crashes Chromium's children. That is the machine's problem, so there is no workaround in the code.
- **Linux libraries:** the headless shell needs about twenty system libraries (from `readelf -d`). Ubuntu 24.04 lacked `libnss3`; Colab lacked ATK, AT-SPI and Xcomposite. Prefer the `t64` package names where apt knows them. `sudo -n`, because a notebook can't answer a password prompt.
- **Fonts preloaded:** weights 300–800 are preloaded, because canvas text drawn before a weight arrives is never redrawn. A family name with a digit must be quoted (`"'Source Serif 4'"`), or canvas falls back to 10 px sans.
- **RequireJS:** when `define.amd` exists (classic Jupyter, VS Code), libraries are fetched and run with `define`/`module`/`exports`/`require` hidden. UMD bundles would otherwise register anonymous modules.

### Templates

- **Isolated dots:** ECharts draws every dot of a line or none. A line with isolated points (`_isolated`) shows dots through a `symbol` function returning `'none'` for connected ones.
  - A custom `showSymbol` hook broke the schema rule.
  - Size-0 dots misplaced `markPoint`s once stacked.
- **Large data:** past `_MANY` (5,000) points, `scatter()` and `line()` set ECharts' own keys. Times are until the last pixel, headless without a GPU, at 700 × 500; the scatter is random normal data, and "zoom" is one wheel step.

  | | 100,000 before | after | 1,000,000 before | after |
  |---|---|---|---|---|
  | scatter, drawn | 48 s | 0.7 s | 14 % after 87 s | 4.4 s |
  | smooth line, drawn / zoom | 0.6 / 0.5 s | 1.2 / 0.15 s | 3.0 / 4 s | 3.7 / 0.2 s |
  | noisy line, drawn / zoom | 10 s / not measured | 1.25 / 0.15 s | not measured | 3.5 / 0.2 s |
  | Python, scatter / line | 1.1 / 1.1 s | 0.8 / 1.0 s | 13 / 13.5 s | 8 / 10 s |

  - **Scatter:** canvas isn't the limit. ECharts adds 400 symbols a frame past 3,000 points, and each frame costs more than the last: 20,000 took 3 s. `large` draws them as one shape. By itself it kept each look's outline, which covered the dense middle in white, and only under 4 px does it draw dots over each other, so see-through ones add up. Size 3 and an opacity from 0.4 down to 0.15 show density to about 100,000 points; lower lost the outliers, so a million fills in at the middle.
  - **`largeThreshold: 0`:** a small group beside a large one would else get other dots. Legend colours are set opaque, or they fade with the dots.
  - **Zooms keep every point:** ECharts 6.1's large mode throws on a series that a zoom has emptied, and the chart goes blank. So `scatter()` gives each zoom `filterMode: 'none'` unless it has its own. The other axis then no longer refits to the points in view.
  - **What large mode ignores:** `visualMap` and functions for size or colour, so those keep the plain dots. SVG draws one see-through shape without density.
  - **Lines:** plain canvas draws a smooth line as fast as sampling does. Sampling is for zooming and for noisy lines, whose long strokes are slow from 10,000 points. The 1 s entry animation, which ECharts gives to under 2,000 drawn points, is what makes 100,000 sampled points draw later.
  - **`minmax`, not `lttb`:** `lttb` thinned the band of a noisy line. `minmax` takes rows, not pixels, and loses a gap inside a run of them, so `_even` allows it only where x is even and nothing is missing. Every 1,000th of the rows may cover up to three times its share, which lets weekends in minute data through at a million rows, not at 100,000.
- **Number x axes of lines:** ECharts rounds an axis out to its ticks, so 1880–2023 drew on 1860–2040, a fifth of it empty. `min`/`max` of `dataMin`/`dataMax` end it at the data, but then ECharts labels the ends too (1880 beside 1890). `showMinLabel` can't tell a round end from an odd one, so the label's function leaves out the ends that miss the step `_echarts_step` works out as ECharts does. Zooming and a `min`/`max` in `options=` still label theirs.
- **Histogram:** a `custom` series, since ECharts has none. `normalize=True` divides by bin width when widths differ.
- **Toolbox:** `saveAsImage`, plus `restore` on bar and line. `magicType` went: it let readers stack rates. The wheel zoom stays, because any inside `dataZoom` blocks page scroll anyway.
- **Facets:**
  - Pixel-placed grids printed as unreadable floats and clipped labels.
  - Per-panel filter transforms saved nothing (23.2 vs 23.0 KB).
  - `_nice` aims at five ticks; four gave 0–150 for data ending at 110.
  - Ink left an 80 px gap under its title until the matrix used the legend's `top` when no legend shows.
  - `(rows, columns)` beat a second keyword.
  - Each shared axis is named once, by a middle outer panel, in the margin outside its plot: a name under every panel ran into the next, and names inside the panels' bounds took a third of a narrow plot.
  - Across three or more columns, a number x axis takes every other tick where that keeps its bounds (160–240 by 40), and every panel axis sets `hideOverlap`: five labels on a 110 px plot ran together, and the width isn't known until drawing. `hideOverlap` alone left uneven labels (160 180 200 _ 240), since ECharts keeps the last one.
  - Stack, `z` and a missing `x` are refused.
- **Signatures:** `scatter(df, "a", "b", "c")` silently drew 3D, so `z` is keyword-only. `palette=` takes a name or list; its old dict of keywords was guessed by nobody, and `_r` covers reversing.
- **pandas backend:** `None` counts as not given, `hist_*`/`boxplot_frame` drop values equal to pandas' defaults, and anything unhonoured raises. Defaults follow pandas.
- **Labels inside marks:** ECharts picks a label's colour from three greys by a rough lightness rule, down to 2.6:1 on ink's Viridis. `pickLabelInk` in `chart.js` replaces that rule on zrender's prototype, for our charts only, with whichever of black and white stands out more: 4.58:1 or better on any colour. A look's own ink and paper can't promise that (light's meet at 3.99:1). Per-cell colours or `rich` styles in the options would have beaten a user's `label.color`.
- **Heatmap scales:** a diverging scale runs through the theme's surface, because RdBu's pale middle glared on dark cards.
- **Decimals:** they become floats, since Decimal raises when mixed with float.
- **pandas scalars:** `Period` and `Interval` become text. There is no general `str()` fallback, which would draw a mistake instead of raising.
- **Fine numpy dates:** `datetime64` finer than µs makes `tolist()` return integers; `_fine_dates` writes the same text pandas would.

### Themes

- **Names:** looks are named for how they look. `"dark"` is notecharts' own, because most people typing it didn't want ECharts' stock dark. Ink was `"paper"` until it was found documented for slides.
- **Palette:** the light/dark palette's first six colours stay apart under common colour-vision deficiencies (worst pair ΔE 11, Machado 2009). ECharts 6's palette has a slate that vanishes on dark; Viridis-like palettes make neighbours look alike.
- **Ink:** stays monochrome, three greys ΔE ≥ 25 apart. A hue as second colour read as the point.
- **What a theme can't do:**
  - pick a subtype (`legend.type: 'scroll'` is set by `_chart`);
  - give a shadow its series' colour;
  - fill only some lines (`line.areaStyle` fills all);
  - round only some corners (bar radii stay 4 px).
- **Position defaults:** a theme's `right` doesn't clear ECharts' default `left`. The toolbox once wrapped into the plot. A look that sets one side sets the other (`'auto'`), and a test checks this.
- **One left edge:** ECharts pads a title and a legend by 5 px inside their `left`. Looks with the legend above made up for it in the legend alone, so the title sat 4–6 px further in. `_head` now starts both at the look's `left`, the plot's edge, without padding at the sides. A big letter still brings its own space, 1–2 px.
- **Axis types:** `timeAxis`/`logAxis` copy the category and value axis styles; dates were 2.5:1 contrast on studio.
- **Calendar:** ECharts draws a calendar's days white with a `#ccc` frame, and its year in sans-serif whatever `textStyle` says; on dark looks the frame showed as white dots between heatmap cells. `_furniture` gives it the look's surface, rules, greys and font.
- **Marked areas:** ECharts fills a `markArea` with its series' colour, which in ink and academic was a solid grey block behind the line. `_furniture` gives it a 14 % tint of the look's muted grey.
- **Lines turned into bars:** ECharts keeps a series' style when the toolbox's `magicType` changes its type, so the ring that light and dark draw round a line's dots became a border on the bars, and at 123 months it covered them. A theme can't undo it under `bar`, since it only fills in what a series lacks, so those looks set the width in `magicType.option`, and set it back for lines.
- **Look-specific fixes:**
  - academic's legend sets `borderWidth: 0`, because chips inherited a black outline;
  - top-legend looks set `nameGap` 8, because axis names read as a second legend row;
  - sequential scales change lightness in one direction (studio's equal-lightness stops read as categories);
  - `onZero: false` everywhere.

### Typo warnings and types

- **Cost:** about 0.2 ms per chart, and 7 ms once to load the 110 KB index.
- **Root aliases:** `baseOption`, `options` and `media[].option` point back at the root.
- **`color`:** every series gets `color`, which once warned as a near miss of `colorBy`.
- **Stub size:** classes with identical fields are written once, 29 MB of docs → ~1 MB stub. `Option` is `dict` at runtime, so importing never loads it.
- **Arguments:** `Chart` takes `Option | dict`, because a dict built first infers as plain `dict`.
- **Signatures:**
  - `PaletteName` (185 names) is the one named alias, a `TypeAliasType` at runtime.
  - `from __future__ import annotations` once turned every annotation into a string in notebooks.

### Packaging

- **Build backend:** setuptools staged files in `build/` and never deleted them, so a wheel once shipped the deleted `templates/` package beside its replacement. `uv_build` packs the tree as it is.
- **Docstrings:** pandas' decorator-built docstrings drifted, and Pyright can't see text formatted in at import. So every docstring keeps its full text and a script syncs the copies.
- **`Args:`, not FastAPI's `Annotated[type, Doc("...")]`:** tried on `bar()` in Pylance 2026.2 and IPython 9. Hovers and hints showed no parameter text at all, and `?` printed every `Doc` as an escaped string inside the signature.
- **Docstring lines:** hard-wrapped, not left to reflow. `?`, `help()` and notebook tooltips show text as written, so a long line scrolls or wraps without its indent, and Markdown hovers rejoin wrapped lines anyway. 80 columns, because tooltips are narrow.

### Docs site

- **Jobs, not features:** the first guides described the library: 56–321 words a page, "you" almost never, and new toy data in every block. Next to Supabase's and Stripe's docs, their pages walk a reader through a job to a result the reader can check. The house style for docstrings and this file had been carried over to the guides. The rules in §6 "The docs site" came from that comparison (`docs/REWRITE.md`).
- **Reference from docstrings:** each page is the docstring, rendered verbatim to MDX by `docs/tooling/reference.py`, with `sync_docstrings`' parser. Text is plain by rule, so only calls, keywords, quoted values, literals and URLs are marked up. Docstring examples become ` ```python run ` blocks, one per shown result.
- **Charts are built at build time:** `snippets.py` runs every block and stores `_bundle()`; the page draws it with the library's `chart.js`. No Python in the browser to read a page, and one rendering path. Looks with a dark twin store both, for the site's dark mode.
- **HTML a call displays:** `browse_palettes()` displays its swatches instead of returning them, so `snippets.py` keeps that HTML and `Example` puts it in a shadow root, because its `.nc-card` is also our cards' class. The playground shows it in a sandboxed frame, since a shared link can hold any script. No page style reaches into either, so both load `styles/scrollbars.css` themselves. The swatches share one click handler: a copy on each made all 185 palettes 410 KB, now 91.
- **One file per example:** a guide's `python run` blocks ran in one namespace per page, so each block's playground link packed every block before it, imports repeated and data defined twice. An example is now a file, `docs/examples/<id>.py`, that runs alone; a `# ---` line marks where a step's new lines start, and the page shows those with the rest a click away. The build keeps its chart, the dark twin, the data's first rows and `to_python()`; the chart in every look goes to `public/nc/looks/<id>.json`, fetched only when a reader opens Looks, because nine payloads per example would weigh down every page. `python run` blocks stay for the generated reference.
- **`<nc-chart>` is a custom element** that waits while it has `data-wait`, which `Example` removes in an effect: drawing before React hydrated it gave React DOM it didn't render, and it threw the page away. Effects run only once hydrated; Astro's dropping `ssr` came too soon once pages had a last-modified date.
- **Cards are not links:** a card's title is its link, stretched over the card in CSS, because a See also card's text holds links and links can't nest (the browser splits them, and hydration fails).
- **Sätteri, not remark:** Fumapress compiles MDX with Sätteri, whose plugins are visitor objects. The lookup is engine-neutral (`tooling/examples.ts`); only the wrapper is Sätteri.
- **Playground:** Pyodide in a worker, the wheel built from the same commit, IPython stubbed (it is only for notebook display, and saved its download). pandas and a first chart are warmed up during loading: the first run fell from 6.9 s to 50 ms. Charts draw in a sandboxed frame with `chart.js` inlined, since an opaque origin's script requests are refused by dev servers. A Pyodide proxy returned from an async function hung as a thenable, hence `{ run }`.
- **Playground start-up:** a warm visit took 17.4 s, with downloads only 0.3 s of it (the CDN cache worked): booting Pyodide 5 s, packages 2 s, micropip resolving from PyPI 1 s, and `import pandas` 7 s, because Pyodide's wheels ship source and every visit compiled it. `tooling/playground.py` now precompiles numpy, pandas, their dependencies and our wheels with CPython 3.14 (checked-hash `.pyc`, the version Pyodide runs) into archives it unpacks beside Pyodide's packages, with no micropip: 9 s in a bare worker, 11.5 s on the page. Every other page downloads the files when idle (`ahead.ts`), except on phones, and the worker starts before React (`boot.ts`, kept by `sideEffects`) and lives across in-site navigation, where a second visit is ready in 0.3 s.
- **Python's snapshot:** the build starts Python in the export browser, imports the 256 standard modules a full start needs and keeps its memory (`tooling/snapshot.js`, 7.4 MB). Starting from it takes the playground from 10–13 s to 5–5.5 s, and all 96 examples that run there gave the same result either way. numpy and pandas can't be in it: Pyodide restores memory, not the compiled libraries beside it.
  - `_loadSnapshot` is private to Pyodide, so any fault falls back to a plain start, and a build that can't make one only warns.
  - `random` is seeded again after it, or everyone would draw the same numbers.
  - Letting each browser make its own was as fast on later visits, but most readers may come once.
- **Python started ahead:** `ahead.ts` starts it when a reader follows a first link within the site, and the playground is then ready in 0.3 s. Not on load: it takes 14 s of CPU and about 300 MB in every tab, for tabs that are mostly read and closed. Computers with under 8 GB (Chromium tells) are left out, and phones and Save-Data also download nothing until the playground is opened. One shared worker for all tabs would save memory, but an endless loop in one script would stop them all.
- **Playground caching:** a first visit downloads 28 MB, later ones nothing. jsDelivr lets Pyodide's 14 MB stay in the HTTP cache for a year, but GitHub Pages gives our files ten minutes and an ETag from the time of the deploy, so each deploy sent 6.6 MB again. Our files are now named by their contents and kept in Cache Storage, where the worker looks first and deletes the last build's. The name comes from what goes in, because CPython doesn't write the same bytecode twice. notecharts has its own archive, so a release costs 0.5 MB. `playground.json` is always revalidated: an old one would name archives that the deploy removed.
- **Example pages:** each example file is `/examples/<id>`, the playground with that file and the chart the build drew, so nothing waits for Python to be read. `/playground` opens on one too (`playground-start.py`), and the code is in the page itself until the editor has loaded. A link per file also ended the hash links that stacked every earlier block of a page; a `python run` block still carries the earlier ones only when it can't run alone. Pickers for the look and renderer, a Dark button and PNG and SVG downloads stood round the chart until they outweighed it: the code sets the first two, and the chart's own toolbox saves it. That needs `allow-downloads` on the frame, without which its icon did nothing.
- **Examples page** (`/examples`, once the Showcase, a name `showcase.py` keeps because `examples.py` is taken): the skill's recipes are its source, so a recipe exists once; `showcase.py` runs each, writes its example page and a thumbnail (a failed export leaves a bare card, not a failed deploy). Thumbnails are drawn at twice the recipe's size and fitted onto one 1600 × 1200 AVIF canvas in the chart's own background colour (about 17–66 KB each), because recipes differ in size and the grid needs cards of one size. A recipe reads its data from jsDelivr, because the playground's Python has no `vega_datasets` and ECharts' own server allows only its own origin; one that imports what the browser lacks (`opensimplex`) is shown and drawn, not run.
- **Releases page:** `releases.py` writes it from the GitHub API at build, keeping the last answer in `.cache/` (anonymous requests hit GitHub's limit quickly; the docs workflow passes its token). Notes are escaped for MDX and stripped of emoji, and the site's word checks skip the page, since GitHub is where it is written.
- **Reference in one column:** a page runs its examples, one at a time behind tabs, then the signature at full width with long choices wrapped, then the parameters as a ruled table: name, type and default on the left, meaning on the right. Parameter names are headings, so the table of contents lists them.
  - Until then the examples sat in a sticky second column, as Stripe's do. Stripe's code belongs to the paragraph beside it; ours didn't, and stayed on "Basic" while the text moved on. At 1536 px each column was 434 px, against 653 for `bar()`'s first example and 1,199 for its signature, and `Chart()` had 448 px of examples beside 4,229 of text.
  - A tab is named by the caption before its examples, and results under one caption share a tab: one tab a result gave names like "Example 3". So a caption's words up to its first comma must name the example, and one that ends by assigning a chart needs a last line that shows it.
  - The six style keywords have their own section. They were folded away when the column was narrow.
- **Landing page:** art and live charts take turns and never mix. The page before it (scrolling scenes with bars, patterns and a "1M" in dots) merged the two, to the cost of both: the art had to explain something, and the charts lost their axes and couldn't be used. `/features` stays, linked from it, for the comparison of libraries.
  - The art is one form, from the logo: a ring cut into eleven steps, wound like a shell, and straightened into rows. Pieces sink under the pointer, the one it is on takes a second colour (the only piece that has it, or it would look pointed at), and a click turns its ring by a notch. It is WebGL2 by hand (`relief.ts`), one draw call and one for the shadows: 7–12 ms a frame at 1800 × 1055 on an Intel UHD 620, timed with a `readPixels` after each. It draws only in view, and one still picture under reduced motion.
  - The art's blue and teal are the light mode's in both modes (`--nc-cover-*`): it is drawn once, not again when a reader changes the mode.
  - Charts come from `/charts/<id>.json` when near (`<nc-chart data-src>`), so 107,608 stars (395 KB) cost nothing to those who don't scroll to them.
  - A chart and what goes with it fit one screen: the code is four columns of twelve, one or two arguments a line, and the looks are a grid under it, beside the chart they change. Heights follow the window's.
  - The gallery is the README's four kinds of picture, live, on dark in both modes and all 4:3, with Amazon's bars in place of the bundle of lines. Six showcase recipes came first: each has its own size and colours, and together they looked like a pile.
  - The dense chart is stars, one sharp square each, in 48 colours along x. ZIP codes in ten colours came first, and at three see-through pixels a dot the map looked blurred. Its margins are fixed (`outerBoundsMode: 'none'`): ECharts 6.1, fitting them to the labels of an `inverse` axis, squashed the plot from 314 to 91 px at some steps of a zoom. Axes that aren't flipped never did.
  - The wheel moves the page until a chart is clicked: a chart that zooms would catch every reader scrolling past.
  - `landing.ts` is in `package.json`'s `sideEffects`. The last page's script wasn't, so the build dropped it, and the deployed page stood still while the dev server's worked.
  - A browser pane in the background runs at one or two frames a second, whatever the page does.
- **Features page:** `/features` tells more than the README's opening does, at the length the README can't afford: the cards, then each feature at work, a short comparison and the limits. It replaced `/why`, nine claims each with its proof and its cost, which said less to a reader deciding than the README did. A page that was only a comparison came between and left out what notecharts is.
  - The comparison is one chart in five libraries, each written as its docs do and shown at one size in one place. Settings that would misrepresent a library are set for it: pyecharts' zoom crops the data by default, and Altair's axes start at 0.
  - `scripts/compare_libraries.py` draws the pictures and measures the notebook sizes, by hand: the site's build would need all four libraries.
  - No element there may have the id `echarts`: browsers make it `window.echarts`, and chart.js takes the library for loaded.
- **Options reference:** `options.py` writes a page per component and series type (70) from the `option.json` that `generate_option.py` reads, as a small MDX page and a JSON tree that `OptionTree` draws server-side (7,000 keys as MDX would compile slowly). Each key shows its path as Python and ECharts' first paragraph, nested in collapsible rows; keys with nothing under them share one page. The text is Apache-2.0, said on every page, and the site's word checks skip it. Search doesn't scope to it yet.
- **Two versions, one deploy:** a repository has one Pages site and each deploy replaces all of it, so every run builds both branches. The `github-pages` environment must allow both to deploy.
- **Served under `/notecharts`:** GitHub Pages serves a project site under its name, set once as `base` in `astro.config.mjs`. Fumapress prefixes the sidebar, navigation and Markdown links itself; our own components put a site path through `components/url.ts`. Content keeps writing `/docs/...`.
- **Fumadocs' layout, our surface:** the first version drew a drafting look (chamfered cards, `◇` rules, `001` numbers, halftone fields), and the second was Fumadocs as it comes. Now its layout stays and `adapters/fumapress/theme.css` sets its look, by resetting Tailwind's own steps in `@theme` (radii and shadows to nothing, semibold to 700, `text-xs` to 14 px), so a Fumadocs update stays square without a list of selectors. `primary` is the text colour, not blue, because Fumadocs writes text in it.
- **Code colours:** `light-plus` and `dark-plus` come with both highlighters, Fumadocs' for the guides and Astro's Shiki for the pages in `src/`. The playground's CodeMirror takes no such theme, so `tokens.css` holds the same colours for it. A scheme of three tones in the brand's colours came first; it looked bare, and readers had to learn it. Light+'s numbers and types are 4.1:1 on the grey, a little under the 4.5 the rest of the text keeps.
- **Word wrap:** `adapters/fumapress/CodeBlock.tsx` puts a wrap button beside Fumadocs' copy button, off until pressed, except in signatures, which start wrapped. Pages in Astro use `adapters/fumapress/Code.astro`, the same block around Astro's highlighter, so no code block goes without either button.
- **Bun:** the site installs with Bun and `bunfig.toml` runs its tools (Astro, tsc) on Bun's runtime, not Node.
- **Site charts fill their box:** every chart on the site draws at the width of its container; a height it set is kept as its box's least height, and one it left at the default gets the site's (`snippets.site_height`). A size equal to the default counts as unset, because settings read back as CSS (`"700px"`): comparing with `700` never matched, and every example drew at 700 × 500. The landing gallery was a sideways scroller of recipes at their own pixel sizes, with cards stretched past shorter charts.

### Brand

- **Palette by role:** `scripts/brand.py` holds the brand's colours: paper, text, muted, quiet, blue and teal for light and dark, white, and one ramp. It replaced a sunset ramp with orange and sleet greens; tried before those were BluYl, jade and lime (neon), four unrelated colours (busy) and single hues (flat at README size).
  - Roles, not shades: a first version had 19 swatches in four families, and in-between shades are how a palette drifts. Lines are the text colour at 14 %.
  - The ramp is used whole, for decoration and scales of values. Its inner colours are never used alone.
  - Blue leads and teal marks. Both are for fills and marks; the one that is also text is blue on light paper. On dark, a link is text underlined in teal. White on the light mode's blue, and dark text on the dark mode's teal, work in both modes.
  - At most three series: blue, teal, quiet. Teal is 2.0:1 on light paper, so it draws bars, areas and thick lines there, not thin ones.
  - Why these values: dark mode's teal vanished on paper (1.3:1), and a teal dark enough for text looked dull. The light mode's blue sank into the dark paper as a line (2.6:1; `#3f4cff` is 3.3:1), and a blue light enough for text turned lavender. The paper is pure white: a warm one (`#f6f4ee`, then two fainter tints) showed as a box on GitHub's white page and dulled the blue. The greys are neutral because warm ones looked brown beside it.
- **Banner:** white on blue, one image for GitHub's light and dark, drawn by `examples/ammonite-logo.ipynb` as one chart and linked to it: an ammonite shell, which is a single rose of 11 slices, and the name as the chart's title.
  - One rose, not one per whorl: stacked roses looked more like a fossil but turned to mush at icon size, and whorls painted by gradients looked like a dartboard. Slices shrink by the golden ratio every half turn.
  - 11 slices: 10 and 8 put lines upright or level, from 9 down it reads as a fan, and ECharts' own logo has 8.
  - The name on one line, the shell on its left. Stacked, "note" left a hole above "charts" and the shell outweighed the letters; on the right, the shell's cut-away corner left a dent after the "s".
  - The shell is 1.85 times the height of the h, near Polars' bear to its P; at 2.35 it takes over. The name lines up with the shell's centre of mass, since the tall first slice pulls the middle of its outline too high.
  - The notebook is the logo's one source, so it spells out its two colours to run alone; a test checks them against `brand.py`. Its positions are for the SVG renderer: canvas text sits 0.07 em higher.
  - Gaps and corners are the same for every slice. Scaled with the slice, the small ones looked pinched; the corners are as round as the slices' inner ends allow.
  - The ripple is CSS inside the SVG, added after the export: GitHub shows a README's SVG as an image, where scripts and hover don't run but inline styles do (`raw.githubusercontent.com` allows them). It scales each slice by ECharts' own hover growth, 5 px. It is off for readers who ask for less motion.
- **README:** opens as Polars' does: one paragraph, five plain bullets, a link to the docs and the skill. The cards, the comparison, the example charts and the quickstart follow. Palettes, fonts and charts as code are left to the docs. Every long code sample has its picture under it, because the old README's longest ones had none.
  - It says at once that ECharts draws the charts, and gives templates and ECharts options as the two ways in, DataFrames first.
  - Notebooks are the first of three places it works, not what it is: it also runs in scripts and web pages.
  - Its pictures sit on GitHub's dark page colour, as the gallery's do. PyPI shows the same file, so there is no Mermaid: it would print as code there.
- **Cards:** three features in plain words, each with a pattern that acts it out. `make_cards.py` draws them with notecharts and moves them with CSS, as the logo is.
  - Headings name the feature and the small text says what you get. Versions built on one big number read as selling.
  - "A million points" is the most that was timed (Large data, above). 2–50× is the range measured for data alone, GeoJSON to dates and numbers.
  - The text sits left, then across, then right, so the three read as one row.
  - The pictures on the outer cards turn about the corner behind their words. Points that each crept outwards looked jittery: 125 movements, slower than a pixel a frame.
  - The points are a sunflower's spirals (phyllotaxis) turning and growing as one, built from rings of 40 evenly spaced ones. Nine rings larger and turned by as much as nine rings are, the field is itself again, and the loop is that movement. Bands that turned at their own speeds, drifting apart and lining up again, read less well.
  - The points are holes in a dark picture that moves over a still gradient. Points that carried their colours would all change them as the loop restarts, and fading them on the way took the three cards from 60 frames a second to 25.
  - What moves must be cheap to redraw. Six copies at double density ran at 8 frames a second with the beams as 600 polygons, and at 60 with them as one JPEG that turns. The three cards together, once each, run at 60. A conic gradient in a `foreignObject` was as fast and smaller, but wasn't tried in Safari.
- **Gallery:** four pictures with no words, each a different kind: a bundle of lines, a network, a map, 3D. The parliament, sankey and annotated line need their text. The bundle is made-up data, shaped for the picture. Bars came before it: their flat base and straight sides looked boxy beside three free-standing shapes. Mirrored, it looked stiff; small and dense on the left against tall and open on the right balances without matching.
  - The bundle's lines are drawn twice, plainly and then faintly with `blendMode: 'lighter'`. Plain alone made the knot a flat teal blob, and `lighter` alone burnt it out to white and left the ends dim.
  - One scale for all four, from the 3D notebook: navy, blue, teal, white. The network takes more than three of its colours, because nobody reads values off a showcase.
  - The background is GitHub's dark page (`#0d1117`, its `--bgColor-default`), so the pictures have no edges there. Transparent ones lost their pale half on white, which is PyPI's page and GitHub's light one.
  - JPEGs, drawn at 4 pixels to one and halved by Pillow with full colour detail: 0.7 MB for the first four, one of them a point cloud, against 1.3 MB as PNG and SVG at a lower resolution. The browser's own JPEG halves the colour detail, which dulled the network's thin blue lines.
- **Badges:** labels in the light mode's text colour, values white on blue. Pale values faded into GitHub's white page. The README's heading icons are the dark mode's blue, since one colour serves both of GitHub's modes and the light mode's is too dim on the dark one.
- **Site:** the first palette (a sunset ramp, orange and sleet greens) read as beige and brown on pages, and orange failed as text on white. The site now has the README's colours.
  - Pure white looked dull with nothing beside it. A slight grey behind code gives it something to be white against; near-black code blocks were the other idea, and too heavy on pages that are half code.
  - Blue is kept off everything that isn't the current page or an action, so a page's one blue block always says where you are. Pressed tabs, chips and hovered cards were blue at first, and competed with it; in the text colour they left the pages without a second colour. Solid teal was louder than the main button on dark, so they have a teal line. Teal on the current section and under light links came and went: it gave "you are here" two colours, and marked too much to be a highlight.
  - The landing page's install box had a small grey line under it explaining the agent skill. The tab's name says enough; lines like that are what the rule against subtitles is for.
- **Charts keep their looks:** docs examples render in notecharts' own looks; the brand colours dress the page around them.
