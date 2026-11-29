# AGENTS.md

**notecharts** renders Apache ECharts in Jupyter, VS Code, and Colab. You write ECharts options exactly as they appear in the official docs, as a Python dict. notecharts handles loading the libraries, Google Fonts, palettes, compressing the payload, and exporting to images. The goals are an API that is thin and unsurprising, small and clean code, and fast rendering.

## Repo structure

```
notecharts/
  __init__.py        public API and __version__ (the only place the version is defined)
  chart.py           Chart: options -> HTML (display / _repr_html_) or exported bytes (save)
  chart.html         browser template: library loader, payload decoder, chart init
  _serialize.py      JSCode, to_plain (copy + JSON-ready), script-safe JSON
  _codec.py          columnar binary + zstd + Z85 payload encoder (decoder lives in chart.html)
  _fonts.py          finds fontFamily values to load from Google Fonts
  _export.py         PNG/JPEG/SVG export: finds a local Chromium, runs chart.html headless
  _assets.py         ECharts/ECharts-GL/fzstd: CDN URLs, plus cached copies for exports
  option.py          GENERATED TypedDicts for ECharts options; never edit by hand
  palette.py         Palette() / PaletteBrowser() on top of palettable
  templates/         ready-made Bar, Line, Pie, Radar, Scatter (subclasses of Chart)
tests/               pytest; render_in_node.js runs chart.html's real decoder in Node
examples/            notebooks used by the README gallery
```

## Pipeline

`Chart(options)` → `to_plain` makes a private copy (numpy/pandas → lists, dates → ISO strings, NaN → `None`). Then `_make_chart_html` takes one of two paths:

- **compressed:** `extract_columnar` → `serialize_options` → `compress` (zstd + Z85)
- **plain:** script-safe JSON

The result is substituted into `chart.html`. In the browser, the script loads ECharts, ECharts-GL, and fzstd from jsDelivr (through RequireJS when it's present), decodes the payload, and calls `setOption`. `save()` returns HTML directly. For other formats, `_make_chart_html(export=fmt)` builds the same page, pointed at cached local copies of the libraries and with animation off. `_export.render_image` runs it with `<browser> --headless --dump-dom` and reads back the `getDataURL()` result that the page writes into the DOM.

## Architecture principles

- **Thin over ECharts.** Option keys and shapes stay identical to the ECharts docs. Add Python sugar only in `templates/` or `palette.py`, never in `Chart`.
- **Minimal code.** Prefer a few clear lines and the standard library over hand-written helpers. Delete dead code; don't keep it "just in case".
- **One source of truth.** Each fact lives in one place: versions, CDN URLs, codec constants, style tokens. Duplicating it causes drift, as when the exporter and the notebook rendered different backgrounds.
- **No special cases.** If something needs a workaround, fix the abstraction it comes from instead. If the workaround really can't be avoided, record the reason below, not in comments scattered through the code.
- **Never mutate user input.** Work on the `to_plain` copy.
- **Lossless or untouched.** An optimization such as the columnar codec must either reproduce the data exactly or leave it alone.
- **Consistent public API.** Use snake_case Python names, and use `Literal` aliases for enumerated parameters. All templates should accept data the same way.
- **Comments are rare.** Write them only for why something is done, never for what the code does. Put lessons that apply generally in this file instead.

## Lessons and invariants

- **Codec contract:** `_codec.py` and `chart.html` are encoder and decoder of the same format, and the shape and column constants must match. A table is columnarized only when it has at least 4 rows and every column is all finite numbers or all strings. Everything else stays JSON. Integers are kept below 2**51 so that zigzagged deltas stay JS-safe. Changes must keep `tests/test_chart.py::test_options_round_trip_*` green.
- **Header length is in bytes, not characters.** It is the UTF-8 byte length of the JSON text.
- **JSCode** is spliced in as raw JS after JSON encoding, so the browser evaluates the payload with `new Function`, not `JSON.parse`. JSCode works in every export format, because exports run in a real browser.
- **Script safety:** all JSON written into the page goes through `to_json` / `serialize_options`, which escape `<`, `>` and `&`. Payloads are substituted into the template last, so their contents are never scanned for placeholders.
- **RequireJS (Jupyter, VS Code):** UMD bundles register as anonymous AMD modules there. That's why fzstd is fetched and evaluated with `define` shadowed, and ECharts is loaded through `require`.
- **Exporting:**
  - Exports go through the same `chart.html` as the notebook, so there is one rendering path. Don't add a second one, such as ECharts server-side rendering in a JS engine: it can't do 3D and only estimates font metrics.
  - PNG and JPEG must use the canvas renderer, because ECharts' SVG renderer ignores `getDataURL`'s `type`.
  - Let `getDataURL` take the background from the option or theme, and exclude the toolbox.
  - Exports switch animation off and capture right after `setOption`. `getDataURL` draws synchronously, while waiting for ECharts' `finished` event depends on animation frames ticking under the headless browser's virtual clock, which proved flaky.
  - Libraries are loaded from the local cache (`_assets.py`), never from the CDN, because per-export CDN fetches proved flaky.
- **Browser discovery (`find_browser`):** the order is `$NOTECHARTS_BROWSER`, then `PATH`, then known install locations. On Windows the WebView2 runtime comes first because it ships with the OS. Don't pass `--user-data-dir`: headless Chromium already uses a throwaway profile, and Brave hangs on a brand-new one. Pass `--no-sandbox` only when running as root (Colab, Docker).
- **`option.py`** is generated from the ECharts option schema. To change it, fix the generator and regenerate.

## Development

```powershell
uv sync --group dev
.venv\Scripts\python -m pytest tests
```

Tests need Node ≥ 23.8 (it has native zstd) for the browser round-trip tests, and a Chromium-based browser for the export tests. Each group is skipped when its tool is missing. Every bug fix gets a test that fails without the fix.

## Commits

Format: `[<tag>] <scope>: <one-line description>`, imperative mood, lowercase, no trailing period.

- **tags:** `feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `chore`
- **scope:** the area touched, such as `chart`, `codec`, `palette`, `templates`, `renderer`, `packaging`, or `docs`. Use `core` when a change spans several areas.
- **Example:** `[fix] codec: keep nested objects out of columnar tables`

Put details in the body. Keep each commit to one logical change.
