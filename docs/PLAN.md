# notecharts documentation site: plan

Status: first version built (section 15 says what it covers and where it differs from this plan). Target: a docs site whose visuals, UX and writing match
or beat Supabase's, built with Fumapress on Astro, portable to another engine
(Vocs) in a day, and kept in lockstep with the library's docstrings.

---

## 0. Decisions in one screen

| Question | Decision | Why |
|---|---|---|
| Engine | Fumapress on Astro (static output, no adapter) | Islands: zero JS by default; built-in Orama search, llms.txt, `.md` pages, sitemap, RSS, OG images, link validation |
| Portability | Content and components never import Fumadocs; one thin adapter folder does | Vocs is also React + MDX + remark, so only the adapter is rewritten |
| Source of truth for the API | The docstrings. The site renders them verbatim and adds to them, never restates them | "Website is a superset of the in-library docs" becomes a build fact, not a habit |
| Truth of every example | Every `python` block marked `run` executes at build; a failing snippet fails the build | Docs can't drift from the code |
| Charts on pages | Pre-rendered at build by notecharts itself (payload JSON), drawn by the library's own `chart.js` when scrolled into view | One rendering path (AGENTS.md); no Python in the browser to read a page |
| Playground | Pyodide in a Web Worker, CodeMirror 6, sandboxed iframe for output, loaded only on intent | Pages stay fast; the 10+ MB runtime is paid only by people who press Run or Edit |
| Fonts | Google Sans (text, display) and Google Sans Code (code, labels), self-hosted woff2, subset | No third-party request on the critical path |
| Hosting | Cloudflare Pages, static; built on every GitHub release, previews on `main` | Free, fast, and the same host can later run the MCP and AI-chat plugins, which need a server |

---

## 1. Goals and measures

**Experience goals**

1. A first-time reader goes from landing to a chart in their notebook in under two minutes.
2. Any page answers "what does this look like?" with a live chart beside the code.
3. Any code on any page is one click from running, editing and sharing in the browser.
4. Nobody reads the library's source to use it (AGENTS.md goal 5).

**Budgets (checked in CI, section 12)**

| Measure | Budget |
|---|---|
| Lighthouse (mobile) performance / a11y / best practices / SEO | ≥ 98 / 100 / 100 / 100 |
| LCP on a guide page, 4G | < 1.5 s |
| CLS | 0 (every chart reserves its box) |
| JS on a guide page without charts, gzip | < 40 KB (search island + theme toggle) |
| JS added by a page with charts | chart.js (~8 KB) + ECharts from jsDelivr, cached across pages |
| Playground: first run, cold cache | < 8 s on broadband, with staged progress shown |
| Playground: rerun after warm-up | < 300 ms for a template chart |
| Build (full, CI) | < 4 min |

---

## 2. Architecture

### 2.1 Layers

```
docs/
  PLAN.md                    this file
  content/                   ① MDX pages: prose + vocabulary components only
  components/                ② React + CSS Modules; no Fumadocs or Astro imports
  styles/                    ③ design tokens (CSS custom properties), fonts, base
  tooling/                   ④ build-time code, engine-neutral
    py/                      Python: docstrings → JSON, run snippets, gallery, palettes
    remark/                  remark plugins: run-blocks, chart-blocks, api-links
  generated/                 ⑤ outputs of ④ (git-ignored, rebuilt every build)
  adapters/
    fumapress/               ⑥ the only engine-specific code
      mdx.tsx                vocabulary → Fumadocs UI components
      layout.tsx             renderPage, slots, nav
      theme.css              tokens → --color-fd-* variables
  public/                    static: fonts, datasets, wheel, favicons
  astro.config.mjs           thin: press({ components: "./adapters/fumapress/mdx.tsx", ... })
  press.config.tsx           thin: createPress(...).plugins(...).config(...)
  src/content.config.ts      collections (Astro requires this path)
  package.json               Bun (bunfig.toml runs the tools on Bun); scripts: gen, dev, build, check
```

Dependencies point one way: ⑥ → ② ③ ⑤; ② → ③ ⑤; ① uses only the vocabulary.
Nothing in ① ② ③ ④ ⑤ knows which engine renders it.

### 2.2 The component vocabulary (the portability contract)

Content may use standard Markdown/GFM and exactly these components. Each one is
a React component in `components/` (or mapped to an engine built-in by the
adapter). This list is the whole surface an engine switch must cover.

| Component | Purpose | Fumapress mapping |
|---|---|---|
| `<Callout type>` | note, tip, warn, danger | `fumadocs-ui` Callout (`info/idea/warn/error`) |
| `<Tabs>` / `<Tab>` | tabbed blocks, synced by `group` | `fumadocs-ui/components/tabs` |
| `<Steps>` / `<Step>` | numbered procedures | `fumadocs-ui/components/steps` |
| `<Cards>` / `<Card>` | link grids | own component (a See also card holds links, and Fumadocs' Card is one link) |
| `<Files>` | file trees | `fumadocs-ui/components/files` |
| `<Accordion>` | FAQ | `fumadocs-ui/components/accordion` |
| `<Chart id>` | a pre-rendered live chart | own |
| `<Example>` | code + chart side by side, Run/Edit/Copy/Colab | own |
| `<Playground>` | an editable, runnable block | own (lazy island) |
| `<Api name>` | a generated reference entry | own, reads `generated/api.json` |
| `<Signature name>` | one signature line, linked | own |
| `<LookGrid>` / `<PaletteGrid>` | the looks and palettes browsers | own |
| `<Figure>` | image with caption and zoom | `ImageZoom` |

Rules:

- **Props are serialisable** (Fumapress renders content as a separate island).
  Components get ids and names, then read generated JSON themselves.
- **Code fences carry the behaviour,** not components, wherever possible:
  ` ```python run ` and ` ```python chart ` (section 4.2). Fences survive any
  engine; a remark plugin in `tooling/remark/` turns them into `<Example>`.
- **No engine syntax in content:** no `[!toc]`, `<include>`, `[step]` heading
  markers or Fumadocs-only fence meta. Use vocabulary components instead.

### 2.3 Navigation

`meta.json` per folder (Fumadocs format: `pages`, `---Separator---`, links).
It is the simplest of the engines' formats; a 30-line script converts the tree
to a Vocs `sidebar` if we switch. Top-level tabs are root folders (Fumadocs
sidebar tabs), which become Vocs `topNav` entries.

### 2.4 What switching to Vocs costs

1. Write `adapters/vocs/` (MDX component map, `vocs.config.ts`, token mapping).
2. Run `meta-to-sidebar` once.
3. Replace three Fumapress plugins with Vocs equivalents or our own
   (llms.txt is ~40 lines from `generated/` + content; OG images via Vocs).

Content, components, tokens, tooling and generated data are untouched.

---

## 3. Visual design

### 3.1 Fumadocs' own styling, our palette

The first version drew the reference image's technical-drawing language
(chamfered cards, `◇` rules with dotted leaders, `001` numbers, halftone
fields, construction guides, line-art icons). It was taken out: the site now
uses Fumadocs UI's own layout, cards, code blocks and type scale, and changes
only the colours and fonts.

- **Colours:** `styles/tokens.css` holds the brand's sleet, greys and near
  black, a warm paper for cards and orange as the highlight;
  `adapters/fumapress/theme.css` maps them onto the `--color-fd-*` variables.
  Primary is near black in light mode (Fumadocs writes active links in it and
  orange text fails contrast on light surfaces) and orange in dark mode.
- **Fonts:** Google Sans and Google Sans Code, from Google Fonts.
- **Our components** (`Example`, `Signature`, `Param`, `Cards`, the
  playground) are drawn like Fumadocs' own in `styles/components.css`:
  rounded, bordered paper cards.
- **The landing page** uses Tailwind utilities with the Fumadocs colours.

### 3.2 Charts on the site keep their looks

Per AGENTS.md "Charts keep their looks", examples render in notecharts'
looks. With site dark mode, paired looks swap (`light↔dark`,
`ink↔ink-dark`, `echarts↔echarts-dark`); other looks stay as written and sit
on a paper card. Both payloads are generated; the swap needs no Python.

### 3.3 Motion

- View transitions between pages (Astro `<ClientRouter />`), sidebar persisted.
- Everything off under `prefers-reduced-motion`; chart entry animations too.

---

## 4. Content pipeline and docstring sync

### 4.1 The rule

> Docstrings are the source of truth for the API. The site renders every
> public docstring verbatim, then adds guides, galleries and context around it.
> A docstring change reaches the site in the next build with no manual step.
> The site never restates a parameter's meaning in its own words.

### 4.2 Generators (`tooling/py/`, run by `bun run gen`)

One entry point, `python -m tooling.py`, run with the repo's venv so it
documents the code in the working tree. Each generator is a small module that
writes JSON to `generated/` and is skipped when its inputs' hash is unchanged
(`generated/.hashes.json`).

| Module | Reads | Writes |
|---|---|---|
| `api.py` | `notecharts.__all__`, public methods of `Chart`, `Image`, `Video`, `ChartWidget`; `inspect.signature`; docstrings | `api.json`: per symbol: signature (params, kinds, defaults, `Literal` choices expanded), summary, sections (Args by name, Returns, Raises, Examples, See Also), source link with line |
| `snippets.py` | every ` ```python run ` / ` ```python chart ` fence in `content/` (parsed by the same remark plugin, emitted as a manifest) and every docstring `Examples` block | `charts/<hash>.json` (`config`, `payload`, both look variants), `out/<hash>.txt` (stdout), errors fail the build with file:line |
| `gallery.py` | `examples/*.ipynb` (stdlib `json`, like `make_gallery.py`) | `gallery.json`: title, description, code cells, final chart payload, data files used |
| `looks.py` | `THEMES`, `look_of` | `looks.json` + one sample chart per look × chart kind |
| `palettes.py` | `palette._catalog` | `palettes.json` (185 palettes, type, colours) for the palette browser |
| `options.py` | `_option_keys.json` | `options.json` for playground completions |
| `art.py` | — | `art/*.svg` (section 3.6) |

**DRY with the library:** the docstring section parser in
`scripts/sync_docstrings.py` (`sections`, `entries`) moves to
`scripts/docstrings.py` and both the sync script and `api.py` import it. One
parser decides what a docstring means.

**Docstring text to HTML:** docstrings are plain text by rule (no Markdown),
so the renderer is small and exact: paragraphs, `- ` lists, indented code,
and auto-links. A name followed by `()` or `=` that is a public symbol or
parameter becomes a link (`bar()` → `/reference/bar`, `facet=` →
`#facet`). Nothing else is reinterpreted.

### 4.3 How a page uses it

```mdx
---
title: bar
description: Bars from a DataFrame, grouped, stacked or faceted.
---

<Api name="bar" />          {/* signature, summary, every arg, returns, raises */}

## When to use bars          {/* site-only prose: the superset */}
...
```python chart
bar(sales, x="month", y=["online", "in store"], stack=True)
```
```

The reference page for each symbol is generated **in full** from
`api.json` (one route per symbol, no MDX needed); guide pages embed parts with
`<Api name section>`. Hand-written MDX may add an optional
`content/reference/<name>.extra.mdx` that the generated page appends: usage
notes, more examples, related recipes.

### 4.4 Guards (tests, so drift fails CI)

In `tests/test_site.py` (default run, no Node needed):

1. **Coverage:** every name in `notecharts.__all__` and every public method has
   an `api.json` entry and a reference route.
2. **No orphan references:** every `<Api name>` and every `/reference/...` link
   in `content/` names a symbol that exists, and every `section`/param anchor exists.
3. **No restating:** a hand-written page may not contain an `Args`-style
   definition list for a public symbol (regex on `**param** —` patterns); use `<Api>`.
4. **Snippets run:** `snippets.py --check` executes every run/chart fence;
   docstring examples are already run by `tests/test_docstrings.py`.

In the docs build: Fumapress `linkValidationPlugin()` fails on any broken link.

### 4.5 AGENTS.md changes (same commit as the first site code)

- Section 2: add `docs/` and its layers.
- Section 6 "Where knowledge goes": "Docs site, for guides, galleries and
  context; never for a parameter's meaning, which lives in its docstring."
- Section 5 "One commit per theme": a public API change updates docstrings,
  skill and any guide prose in the same commit (the reference updates itself).
- Section 7: `bun run gen && bun run build` in `docs/`.

---

## 5. Information architecture

Top tabs (root folders), each with its own sidebar. Supabase-style: a product
tab bar under the header, a sticky left sidebar, a right "On this page" rail
with the page's actions.

```
Start        Introduction · Installation · Quickstart · Notebooks & editors
             · How notecharts works · Coming from plotly / Altair / pyecharts
Guides
  ---Data---         DataFrames & polars · Arrays, dates and missing values · GeoJSON & maps
  ---Templates---    Overview · bar · line · scatter · histogram · boxplot · heatmap · pie · radar
                     · Grouping, stacking & small multiples (group=, stack=, facet=)
  ---ECharts---      Writing ECharts options in Python · Converting JS examples (from_js)
                     · JavaScript in options (JS) · Option types, completion and typo warnings
  ---Looks---        The nine looks · Adjusting a look (theme) · Colour (palette, gradient)
                     · Fonts · Size and defaults (set_defaults)
  ---Motion & 3D---  Animation and timelines · 3D with ECharts-GL
  ---Output---       Images (PNG, JPEG, SVG) · Videos (GIF, MP4, WebP) · HTML pages & offline
                     · Browsers for export · Colab, servers and Linux
  ---Interactive---  The widget and click events · pandas plotting backend
  ---Code---         to_python and to_js · Embedding in Flask, Dash and other apps
  ---Production---   Performance and payload size · Security (JS, CSP) · Troubleshooting
Gallery      18 examples from examples/, filterable by form and look
Looks        side-by-side look browser; palette browser (185); theme() builder
Reference    generated: Chart and methods · templates · theme · palette · gradient
             · browse_palettes · set_defaults · from_js · JS · install_browser
             · Option · OptionWarning · Image · Video · ChartWidget
Playground   full-screen editor
AI           Using notecharts with agents (the skill) · llms.txt · Markdown pages
Changelog    from GitHub releases, on a version ruler
```

Each guide page follows one template:

1. Title + one-sentence description (frontmatter).
2. The plainest working example, live, above the fold.
3. Progressive sections, each with its own example.
4. "Reference" strip: the `<Api>` signatures it touched, linked.
5. "Next" cards (two), chosen by hand in frontmatter `next:`.

---

## 6. Page experience (Supabase parity and beyond)

| Feature | How |
|---|---|
| ⌘K search with API symbols ranked first | Orama static index; `buildIndex` adds symbol pages with a boost and breadcrumbs; keyboard-only flow |
| Copy page as Markdown / open in ChatGPT/Claude | Fumapress llms plugin (`.md` per page) + our "Page actions" menu in the right rail slot |
| Live chart next to every code block | `<Example>`: code left, chart right on ≥1100 px; stacked on mobile; tabs `Chart · Python · JS (to_js) · Options` |
| Run / Edit in place | `<Example>` toolbar: Run (Pyodide), Edit (turns into `<Playground>`), Copy, Open in Colab (pre-built notebook link), Open in Playground (state in URL) |
| Synced tabs | `Tabs group="pkg"` (pip / uv / conda / poetry), `group="df"` (pandas / polars), remembered |
| Two-column reference | Left: summary, args, returns; right: sticky examples with live charts, scrolled in step with the arg in view |
| Parameter anchors | `#facet` links to a param; hover shows a copy-link icon; `Literal` values shown as chips |
| Look switcher on any chart | A small `light · dark · editorial …` chip row re-renders the payload in another look (theme payloads pre-generated per look for gallery items) |
| Feedback | "Was this helpful?" with a text box → GitHub issue link prefilled (no server); later the Fumapress Feedback plugin |
| Edit on GitHub, last updated | `site.git` + `lastModified: true` (CI checks out full history) |
| Version badge | Header shows the PyPI version the site was built from |
| OG images | Takumi `getImage` JSX in the site's style: paper card, title, the page's path; Google Sans via `googleFonts()` |
| 404 | Custom page with search box and a broken-axis chart |
| Keyboard | `/` search, `⌘↵` run, `⌘S` share in playground, `[`/`]` previous/next page |

---

## 7. Playground

### 7.1 Shape

- **Full page** `/playground`: editor left, output right, file/dataset tree in
  a collapsible left strip, console under the output. Resizable splits.
- **Inline** `<Playground>` and every `<Example>` in "edit" state: same
  component, compact chrome.

### 7.2 Runtime (`components/playground/`)

```
main thread                         worker (pyodide.worker.ts)
-----------                         --------------------------
Editor (CodeMirror 6)  ── run ──▶   ensureReady():
                                      loadPyodide({ indexURL: CDN })
                                      loadPackage(["numpy","pandas","micropip"])
                                      micropip.install(<site>/wheels/notecharts-<ver>.whl)
                                      mount /data from datasets manifest (pyfetch)
                                    exec(code) with stdout/stderr captured
                                    last expression → Chart? → chart._bundle()
OutputFrame  ◀── {config, payload, stdout, timings, error} ──
  sandboxed iframe (srcdoc, sandbox="allow-scripts")
  runs notecharts' own chart.js with (config, payload)
```

- **One rendering path:** the iframe runs the same `chart.js` the notebook uses;
  the worker returns `_bundle()`, exactly what the widget sends.
- **The wheel:** built from the same commit (`uv build`), copied to
  `public/wheels/`, so the playground and the reference describe the same code.
- **Isolation:** the iframe has no same-origin access, so `JS(...)` from a
  shared link can't read the site. The worker can't touch the DOM.
- **Interrupts:** `SharedArrayBuffer` interrupt buffer when cross-origin
  isolated (COOP/COEP headers on `/playground` only), else terminate and
  restart the worker; a Stop button either way.
- **Exports in the browser:** PNG/SVG through ECharts' `getDataURL` in the
  iframe (headless Chromium export doesn't exist in WASM); `save()` in the
  playground explains this and offers the in-browser download.

### 7.3 Loading strategy (async, lazy)

1. Page load: nothing. The `<Example>` shows the pre-rendered chart.
2. Pointer enters an Example toolbar or the playground route: `<link rel=prefetch>` for `pyodide.js` and the wheel.
3. First Run/Edit: spawn the worker; progress shows stages
   (`runtime → numpy → pandas → notecharts → ready`) with sizes.
4. The worker lives for the tab; every Example on the page shares it.
5. The HTTP cache keeps Pyodide packages; a service worker (only on
   `/playground`) caches the wheel and datasets for offline reruns.
6. Later, if it holds up: a Pyodide memory snapshot after imports, to cut
   warm-start to ~1 s.

### 7.4 Editor

- CodeMirror 6 (`@codemirror/lang-python`), lazy-loaded with the worker
  (~150 KB gz; Monaco would be ~2 MB).
- Theme from site tokens; Google Sans Code.
- Completion: notecharts names and keywords from `api.json` (with docstring
  summary in the tooltip); ECharts option keys from `options.json` when the
  cursor is inside a dict literal; hover shows the `<Api>` summary.
- Inline errors: traceback line mapped to an editor diagnostic.
- Format on demand: none (no Black in WASM); keep it simple.

### 7.5 Sharing and state

- Code in the URL hash: `CompressionStream('deflate-raw')` + base64url. No server.
- `?example=<gallery-id>` and `?symbol=bar` open preset code.
- Last session in `localStorage`; "Reset" restores the preset.

### 7.6 Data

- `public/data/`: a small set used across docs (sales, seattle-weather, cars,
  iris-like, gapminder-like, a GeoJSON). CSV or Parquet ≤ 300 KB each.
- Mounted at `/data/` in the worker; `pd.read_csv("/data/cars.csv")` just works.
- Drop a CSV onto the playground to mount it under `/data/`.

### 7.7 Risks to spike first (Phase 0)

- **`micropip.install` of notecharts:** `ipython` (a dependency), `websocket-client`
  and `palettable` must resolve in Pyodide. `chart.py` imports `_export` at module
  level, which imports `_cdp` → `websocket`; `palette/_browser.py` imports
  `IPython.display` at module level. If IPython's dependency tree fails under
  emscripten, the small fix is lazy imports in those two places, a library change
  with its own commit and test.
- `subprocess` imports are fine in Pyodide; calls fail, and only exports call it.
- Font loading inside the sandboxed iframe (Google Fonts): verify CSP allows it.

---

## 8. Landing page

In Fumadocs' home layout, top to bottom:

1. **Hero:** "Charts that look designed.", a one-line pitch, a
   `pip install notecharts` copy chip, Get started and Open the playground;
   a live chart on the right.
2. **Features:** three cards, Templates, Looks and Exports, each linking to
   its guide.
3. **From a DataFrame:** code on the left, what it does on the right.
4. **From the recipes:** gallery charts at their own size, each opening in the
   playground.
5. **Closing card:** "Write it as the ECharts docs do.", links, and the
   ECharts trademark note from the README.

---

## 9. Writing

- **Voice:** the README's: plain, short sentences, one idea each; second person;
  no marketing adjectives on guide pages.
- **Every page answers:** what it is, the plainest call, what changes it, what to
  check, where next.
- **Examples:** tiny inline data first, a real dataset second. Every example
  runs (section 4.4).
- **Looks are described by how they look** (AGENTS.md), with a render beside
  each description.
- **Source material to mine:** `skills/notecharts/references/` (patterns, looks,
  features, recipes: 3,000 lines of tested guidance) for the guides and gallery
  prose; `research/design/` for "Choosing a chart" and the looks pages. Reuse
  the facts, rewrite for humans; the skill stays the agent-facing copy.
- **Style lint:** Vale with a small house style (banned words, sentence length,
  "the" before look names), run in CI on `content/`.

---

## 10. Search, AI and SEO

- Orama static search (default), index customised to include signatures and
  param names; results grouped Guides / Reference / Gallery.
- `llms.txt`, `llms-full.txt`, per-section `llms-full.txt`, and `<page>.md`
  (default llms plugin). Generated reference pages get a Markdown version via
  `getLLMText` from `api.json`, so agents read the same docstrings.
- Point the skill's `SKILL.md` at `/llms.txt` for the latest reference.
- Sitemap, robots, RSS (changelog), canonical URLs (`site` set).
- Later, with a Cloudflare adapter: Fumapress `mcpPlugin()` (`/mcp` with
  `search`, `get_page`, `list_pages`) and `aiPlugin()` with rate limiting in
  `beforeRequest`.

---

## 11. Performance and code principles

- **Zero JS by default:** content is static HTML; islands are search, theme
  toggle, `<Chart>` (IntersectionObserver, 200 px root margin), and the
  playground (`client:visible`, then dynamic `import()` of the editor and worker).
- **Payloads:** chart payloads are notecharts' compressed format, inlined into
  the page (a few KB each); large gallery payloads load as separate JSON files.
- **ECharts once:** `chart.js` already loads libraries once per page; with
  Astro view transitions it stays loaded across navigations.
- **Images:** SVGs inline; raster via `astro:assets` with AVIF/WebP.
- **Generation is incremental:** content-hash cache per snippet; a full rebuild
  only when the notecharts wheel hash changes.
- **Code size:** each component one file, < 150 lines; no CSS framework in our
  components (CSS Modules + tokens); Tailwind only where the adapter needs it.
- **SOLID in practice:** each generator does one thing and shares one parser;
  components read data through one `generated/` loader (`components/data.ts`);
  the adapter depends on components, never the reverse.

---

## 12. Quality gates (CI: `.github/workflows/docs.yaml`)

On every push to `main` (preview deploy) and every release (production):

1. `uv sync --group dev --inexact`, `uv build` → wheel into `docs/public/wheels/`.
2. `pytest tests/test_site.py tests/test_docstrings.py`.
3. `bun run gen` (fails on any snippet error).
4. `bun run check` (`astro check`, `tsc`, Vale).
5. `bun run build` (link validation fails on broken links).
6. Playwright smoke: home renders; a guide's chart draws; search finds `facet`;
   the playground runs `bar(x=[1,2], y=[3,4])` and the iframe draws a canvas.
7. Lighthouse CI on four pages against section 1's budgets.
8. Deploy to Cloudflare Pages; the release job also updates the README's
   Documentation section link once (first launch).

`fetch-depth: 0` so `lastModified` dates are real.

---

## 13. Phases

| Phase | Scope | Done when |
|---|---|---|
| 0. Spikes (2 days) | notecharts in Pyodide; `chart.js` in a sandboxed iframe; Google Sans files and licences; Fumapress skeleton builds statically | A Pyodide page draws `bar()`; skeleton deploys |
| 1. Foundation | Layers, tokens, fonts, components, adapter, nav, `tooling/py` with `api.py` + `snippets.py`, `test_site.py`, AGENTS.md updates | Reference section fully generated; one guide with live charts; CI green |
| 2. Content core | Start tab, all template guides, Data, Looks, Output guides | Every public symbol linked from at least one guide |
| 3. Playground | Worker runtime, editor, sharing, datasets, inline `<Playground>`/Run on Examples | Budgets in 1 met; Playwright test passes |
| 4. Landing + gallery + looks browser | Section 8, gallery from notebooks, look and palette browsers, OG images | Lighthouse budgets met on landing |
| 5. Polish | Feedback, page actions, keyboard shortcuts, Vale, 404, changelog ruler, migration guides | Launch checklist; README links to the site |
| 6. Later | MCP + AI chat on a Cloudflare adapter; Pyodide snapshots; option explorer from `option.pyi` docs | — |

---

## 14. Open questions

1. **Palette:** brand sleet/greys with a warm paper card (recommended), or the
   reference's beige literally?
2. **Domain and hosting:** decided: GitHub Pages under `/notecharts`
   (`.github/workflows/docs.yaml`, Astro `base`, `components/url.ts`).
4. **Versioned docs:** one "latest" built per release (recommended; Fumapress has
   no versioning), or keep old versions under `/v0.6/`?

---

## 15. First version: what is built

**Built**

- Fumapress skeleton, static output; search, llms.txt, `.md` pages, sitemap, RSS, OG images, link validation.
- Fumadocs UI's own styling with the brand's colours (sleet, greys, near black, warm paper cards, orange
  highlight), Google Sans and Google Sans Code (section 3.1).
- Reference: 30 pages generated from the docstrings (`tooling/reference.py`), with live examples.
- Guides: Introduction, Installation, Quickstart, How it works, Templates, ECharts options, Data, Looks, Colour,
  Exporting. All 109 example blocks run at build.
- Playground: Pyodide worker, CodeMirror, sandboxed output, share links, presets; reruns in ~50 ms after startup.
- Landing page in Fumadocs' home layout; its charts come from the skill's tested recipes.
- `tests/test_site.py`: every public name has a page with every parameter; guide links resolve; guides never
  restate a parameter.

**Differs from the plan**

- MDX plugins are Sätteri visitors, not remark: Fumapress compiles with Sätteri. The lookup stays engine-neutral
  in `tooling/examples.ts`; a Vocs adapter would wrap it in a remark plugin instead.
- Charts draw through a `<nc-chart>` custom element (public/nc/charts.js), not a React island, so they survive
  hydration and add no React code.
- One plain stylesheet per concern (`styles/`), not CSS Modules.
- Fonts load from Google Fonts with preconnect; self-hosted subsets are still to do.
- Fumadocs' own client bundle is about 210 KB raw on every docs page, above the 40 KB budget in section 1.
  The budget needs revisiting or a lighter layout.
- Bun, not pnpm, installs and runs the site.
- Hosted on GitHub Pages at `https://dmunish.github.io/notecharts/`, built and deployed by `.github/workflows/docs.yaml`
  on every push to `main`.

**Not yet**

- Gallery from `examples/`, look and palette browsers, feedback, page actions beyond Fumapress' defaults,
  Vale, Lighthouse and Playwright checks.
