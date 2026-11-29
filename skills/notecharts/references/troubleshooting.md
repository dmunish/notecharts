# Troubleshooting

## The chart is blank or shows an error

- **An error message in the chart's place** comes from ECharts itself (e.g. an unknown series type or a bad option). Look up the key at <https://echarts.apache.org/en/option.html>.
- **Nothing at all, no error:** the libraries load from `cdn.jsdelivr.net` on first render. Check the notebook has internet access; afterwards the browser caches them.
- **Classic Jupyter / VS Code (RequireJS):** supported; libraries are loaded around RequireJS automatically. If an older notebook extension interferes, restart the kernel and reload the page.
- **The chart is 0 pixels tall:** a percentage `height` needs a parent with a height. Use pixels: `height=400`.
- **Series missing with `dataset`:** without `encode`, ECharts maps the first column to the category axis and each later column to one series, in order. Add `"encode": {"x": "col", "y": "col"}` per series, or reorder columns.
- **The DataFrame index is missing:** DataFrames become rows of their *columns*; use `df.reset_index()`.

## Dates and times

- Timestamps become ISO strings **without a timezone** (`"2024-01-01T09:30:00"`), which ECharts reads as **local time** in the viewer's browser. That's usually what's wanted. For UTC, either localize the data (`df["t"].dt.tz_localize("UTC")` → strings with `+00:00`) or set `"useUTC": True` in the options.
- A time axis needs `"xAxis": {"type": "time"}`; with `"category"`, each timestamp is a separate label.
- Dates as strings like `"2024-01-01"` work on time axes too.

## Missing values

- NaN, inf and NaT become `null`. On a line, `null` breaks the line; `"connectNulls": True` bridges gaps.
- Templates skip missing values in `histogram` and `boxplot`; `heatmap` shows them as empty cells.

## Exports (`to_image`, `save`)

- `RuntimeError: Exporting to PNG/JPEG/SVG needs a Chromium-based browser`: install Chrome, Edge, Brave or Chromium, or set `NOTECHARTS_BROWSER` to a browser executable. On Colab, Docker or bare Linux:

  ```bash
  pip install playwright && playwright install --with-deps chromium
  ```

- `RuntimeError: The chart failed to render: ...` carries the JavaScript error, usually an invalid option or a typo in `JSCode`.
- `RuntimeError: The browser did not render the chart.` with browser output: the browser failed to start. As root (Colab, Docker) notecharts adds `--no-sandbox` automatically; elsewhere, try another browser via `NOTECHARTS_BROWSER`.
- **Image is the wrong size:** exports use `width`/`height`; with `width="100%"` the size is the headless window's. Pass pixel numbers, and `pixel_ratio=2` for sharpness.
- **`.jpg`** isn't recognised; use `.jpeg` or `format="jpeg"`.
- **The first export is slow:** it downloads ECharts into a local cache once.
- **3D charts (ECharts-GL) export with the camera inside the data**, a known issue. Use the interactive chart (its toolbox can save an image) until it's fixed.
- **Fonts in images:** Google Fonts are fetched during the export, so the export needs internet for them.

## Fonts

- A font that doesn't show is probably not on Google Fonts under that exact name (`"Source Sans 3"`, not `"Source Sans Pro"`). Locally installed fonts still work.

## Colours

- `palette()` names are case-insensitive; an unknown name raises `ValueError` pointing to `browse_palettes()`. `browse_palettes()` shows every name.
- Qualitative palettes repeat their colours once `n` exceeds their size; use a sequential palette for many series, or fewer series.
- ECharts doesn't read HSV or named-colour functions beyond CSS; `palette()` returns `#rrggbb` or `rgba()`.

## Large data

- Rendering is slow past ~100k points with symbols: `"showSymbol": False`, `"sampling": "lttb"` (lines), `"large": True` (bars and scatter), `"progressive": 5000`, or `scatterGL`.
- Notebook files grow with the data embedded in charts. Round floats (`df.round(2)`), drop unused columns, or aggregate before charting.

## Template output isn't quite right

- Use `options={...}` for small changes; a `"series"` dict applies to every series.
- For anything more, take `chart.options`, edit it, and build a `Chart` from it.
- Templates default to `theme="notecharts"`; pass `theme="light"` for stock ECharts.

## Type checker complaints

- Options passed straight to `Chart` or templates never fail type checks. A variable annotated `Option` is checked strictly: a value of the wrong type is reported, unknown keys aren't. Remove the annotation, or annotate as `dict[str, Any]`, if a valid value is flagged, and report it as a notecharts bug.
