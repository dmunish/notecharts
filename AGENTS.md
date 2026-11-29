# AGENTS.md

**notecharts** renders Apache ECharts in Jupyter, VS Code, and Colab. You write ECharts options exactly as they appear in the official docs, as a Python dict. notecharts handles loading the libraries, Google Fonts, palettes, compressing the payload, and exporting to images. The goals are an API that is thin and unsurprising, small and clean code, and fast rendering.

## Repo structure

```
notecharts/
  __init__.py        public API and __version__ (the only place the version is defined)
  chart.py           Chart: copies the options, builds the HTML fragment, display / save
  chart.js           everything that runs in the browser: decode, load libraries and fonts, render
  js.py              JSCode, to_plain (JSON-ready copy), script-safe to_json / to_js
  _codec.py          compact payload encoder (columnar tables + zstd + Z85); chart.js decodes it
  _assets.py         library URLs (one source of truth) and cached copies for exports
  _export.py         image export: finds a local Chromium and runs the chart headless
  option.py          GENERATED TypedDicts for ECharts options; never edit by hand
  palette/           Palette (_palette), colour maths (_color), names (_catalog), PaletteBrowser (_browser)
  templates/         Bar, Line, Pie, Radar, Scatter on a shared Template (_base) and look (_style)
tests/               pytest; conftest's run_js runs a chart's real chart.js in Node with stubs
examples/            notebooks used by the README gallery
```

## Pipeline

`Chart(options)` copies the options with `to_plain`: numpy/pandas values become lists, dates become ISO strings, and NaN becomes `None`. `Chart._html()` then writes one HTML fragment: a `<div>` and a `<script>` that calls `chart.js`'s function with two arguments:

- **`config`:** JSON with the element id, library URLs, theme, renderer, pixel ratio and export format.
- **`payload`:** `{options, maps}`, either as a JS literal (`compress=False`) or as a compressed string from `_codec.compress`.

In the browser, `chart.js`:

1. loads ECharts, then ECharts-GL and (for compressed payloads) fzstd, once per page;
2. decodes the payload;
3. loads any Google Fonts named in `fontFamily` values;
4. registers maps and renders. It resizes with its container, and shows any error in the chart's place.

For `save()` in an image format, `_html(export=fmt)` builds the same fragment, pointed at cached local copies of the libraries. `_export.render_image` runs it with `<browser> --headless --dump-dom` and reads back the image (or the error) that `chart.js` writes into the DOM.

## Architecture principles

- **Thin over ECharts.** Option keys and shapes stay identical to the ECharts docs. Add Python sugar only in `templates/` or `palette/`, never in `Chart`.
- **Minimal code.** Prefer a few clear lines and the standard library over hand-written helpers. Delete dead code; don't keep it "just in case".
- **One source of truth.** Each fact lives in one place: versions, CDN URLs, codec constants, style tokens. Duplicating it causes drift, as when the exporter and the notebook rendered different backgrounds.
- **No special cases.** If something needs a workaround, fix the abstraction it comes from instead. If the workaround really can't be avoided, record the reason below, not in comments scattered through the code.
- **Never mutate user input.** Work on the `to_plain` copy.
- **Lossless or untouched.** An optimization such as the columnar codec must either reproduce the data exactly or leave it alone.
- **Consistent public API.** Use snake_case Python names, and use `Literal` aliases for enumerated parameters. All templates should accept data the same way.
- **Comments are rare.** Write them only for why something is done, never for what the code does. Put lessons that apply generally in this file instead.

## Lessons and invariants

- **Codec contract:** `_codec.py` encodes and `chart.js`'s `decode` reverses it, so their shape and column constants must match.
  - A table is columnarized only when it has at least 4 rows and every column is all finite numbers or all strings. Everything else stays JSON.
  - Integers stay below 2**51, so zigzagged deltas stay JS-safe.
  - The header length is in UTF-8 bytes, not characters.
  - `tests/test_chart.py::test_options_reach_echarts_unchanged` guards all of this.
- **No template placeholders.** `chart.js` is a plain function. Python passes it a JSON `config` and a `payload`, so data is never scanned or substituted as text.
- **JSCode** is spliced in as raw JS after JSON encoding (`to_js`), so the payload is evaluated with `new Function`, not `JSON.parse`. It works in every export format, because exports run in a real browser.
- **Script safety:** everything written into a `<script>` goes through `to_json` / `to_js`, which escape `<`, `>` and `&`. That includes the compressed string, since Z85 contains `<`, `/` and `>`.
- **Libraries load once per page.** `window.__notecharts` holds a promise per URL, and a library whose global already exists is skipped.
- **RequireJS (classic Jupyter, VS Code):** a UMD bundle registers an anonymous AMD module there instead of a global. So when `define.amd` exists, libraries are fetched and run with `define`, `module`, `exports` and `require` hidden. Otherwise a `<script>` tag is used, which also works for exports' `file://` URLs.
- **Fonts are a browser concern.** `chart.js` finds `fontFamily` values and loads them from Google Fonts. Names Google doesn't serve fail quietly and may still be installed locally.
- **Exporting:**
  - Exports use the same `chart.js` as the notebook, so there is one rendering path. Don't add a second one, such as ECharts server-side rendering in a JS engine: it can't do 3D and only estimates font metrics.
  - PNG and JPEG must use the canvas renderer, because ECharts' SVG renderer ignores `getDataURL`'s `type`.
  - Let `getDataURL` take the background from the option or theme, and exclude the toolbox.
  - Exports switch animation off and capture right after `setOption`. `getDataURL` draws synchronously, while waiting for ECharts' `finished` event depends on animation frames ticking under the headless browser's virtual clock, which proved flaky.
  - Libraries come from the local cache (`_assets.py`), never the CDN, because per-export CDN fetches proved flaky.
- **Browser discovery (`find_browser`):** the order is `$NOTECHARTS_BROWSER`, then `PATH`, then known install locations. On Windows the WebView2 runtime comes first because it ships with the OS. Don't pass `--user-data-dir`: headless Chromium already uses a throwaway profile, and Brave hangs on a brand-new one. Pass `--no-sandbox` only when running as root (Colab, Docker).
- **Templates:**
  - Build only the data-specific options. The title, font, colours and `options` overrides belong to `Template`, and the look belongs to `_style.py`.
  - Never mutate `_style` constants; build new dicts.
  - In `options`, a `"series"` dict applies to every series. That's the one rule beyond a plain deep merge.
- **Palettes:** HSV adjustments snap colours to 8-bit first. Interpolated greys carry float noise, which would otherwise give them an arbitrary hue once saturated. `PaletteName` must list exactly the catalog's names, and a test checks it.
- **`option.py`** is generated from the ECharts option schema. To change it, fix the generator and regenerate.

## Development

```powershell
uv sync --group dev
.venv\Scripts\python -m pytest tests
```

Tests need Node ≥ 23.8 (it has native zstd) for the tests that run `chart.js`, and a Chromium-based browser for the export tests. Each group is skipped when its tool is missing. Every bug fix gets a test that fails without the fix.

## Commits

Format: `[<tag>] <scope>: <one-line description>`, imperative mood, lowercase, no trailing period.

- **tags:** `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `chore`
- **scope:** the area touched, such as `chart`, `codec`, `export`, `palette`, `templates`, `packaging`, or `docs`. Use `core` when a change spans several areas.
- **Example:** `[fix] codec: keep nested objects out of columnar tables`

Put details in the body. Keep each commit to one logical change.
