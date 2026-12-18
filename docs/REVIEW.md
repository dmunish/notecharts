# The docs against Supabase's: review and proposals

Studied 2026-12-18: our site as deployed (`dmunish.github.io/notecharts`), its
sources in `docs/`, Supabase's Python reference
(`supabase.com/docs/reference/python`), its guides and its docs home, and
ECharts' own option docs and examples (`echarts.apache.org`), and Stripe's docs
(`docs.stripe.com`): the home page, "Accept a payment", the Checkout quickstart,
"How Checkout works" and the API reference.

---

## The deep problem: we describe the library; they walk you through a job

Layout, colours and components are not the gap. The gap is what the pages are
*for*. Stripe and Supabase write every guide around a job the reader has
("Accept a payment", "Fetch data"), and walk them from nothing to a result they
can check. Our guides describe notecharts: its parts, its features, its
design. They are accurate, short and well made, and they read like a tour of
the library given by its author.

### What Stripe does, page by page

**Home.** Every link is a job, as a verb phrase: "Accept payments online",
"Sell subscriptions", "Set up your development environment". Products come
second, under "Browse by product".

**A guide ("Accept a payment").**

1. Title as a job, subtitle as the outcome: "Securely accept payments online."
2. **Choose your path first:** tabs (Checkout · Elements · Mobile) and a card
   per option giving its effort, type and how far it can be customised.
3. **Before you start:** an account, the library install.
4. **Numbered steps with imperative headings:** "Redirect your customer to
   Stripe Checkout", "Add a checkout button to your website", "Show a success
   page", "Handle post-payment events". Each step is one action. It says what
   the action does and why, then gives code that builds on the step before.
5. **Verify:** "You should now have a working checkout button…", what to
   click, what you'll see, and "If your integration isn't working:" with four
   checks.
6. **Test:** a table of test inputs and what each should do.
7. **Optional steps,** folded: "Prefill customer data", "Save payment method
   details".
8. **See also:** the next jobs.

**The quickstart:** steps on the left, one complete program on the right with
a live preview of the result above it. Clicking a step highlights its lines
in the program. You can download the whole thing and run it.

**A concept page ("How Checkout works"):** the lifecycle as four numbered
sentences and a sequence diagram, the object model ("A Checkout Session is the
programmatic representation of what your customer sees"), then what is
built-in and what you can customise.

**The reference:** generated, two columns, request and response pinned
beside the parameters. It is the same pattern as Supabase.

### How our writing differs, measured

| Guide | Words of prose | "you" / "your" | DataFrames built | Shape |
|---|---|---|---|---|
| Quickstart | 56 | 0 | 1 | five unrelated features, one sentence each |
| Data | 119 | 0 | 0 | four facts with an example each |
| Templates | 147 | 0 | 3 | a table, then four features |
| Looks | 113 | 1 | 1 | a table, six tabs, two features |
| Exporting | 183 | 2 | 0 | one paragraph per format |
| How it works | 321 | 2 | 0 | a design note |

A Stripe guide runs to a few thousand words and says "you" or "your" in most
sentences. Four differences follow from that:

1. **The unit is a feature, not a job.** Our sidebar reads Templates, ECharts
   options, Data, Looks, Colour, Exporting: the library's modules. No page is
   about something a reader wants, such as "compare sales across regions" or
   "put a chart in a report".
2. **The subject of our sentences is the library.** "Exports render in a
   headless Chromium-based browser." "Tables are packed column by column."
   "Both give a `Chart`." Stripe's subject is the reader, and its verbs are the
   reader's actions: "Add an endpoint… You can configure it with parameters
   such as `line_items` to set the price." Parameters appear with their
   purpose in this task, then link to the reference.
3. **There is no path and no end.** Every section of ours builds new toy data
   (`sales`, `shop`, `long`, `tips`, `weather`) and stands alone. Nothing builds
   up, so nothing ends in a result the reader can check. No page says "you
   should now see…", and none says what to do when it doesn't work.
4. **The pages never help choose.** Template or `Chart(options)`? Which
   template for my question? Which look for a paper? PNG or SVG? Stripe opens
   most guides with that decision and a comparison. We give a table of what
   exists and leave the choice to the reader.

### Where it comes from

The house style was written for AGENTS.md and docstrings: dense, one fact per
sentence, nothing said twice ("Keep each entry to the fact and its reason",
"a guide links to a parameter instead of describing it again"). That is right
for the reference: Stripe's API reference is terse too. Carried over to the
guides, it produced pages that are correct, short and free of repetition, and
it left out the reader's job.

Stripe repeats itself on purpose. `line_items` is explained in the guide for
that task, in the concept page and in the reference, each time for a different
moment. Repeating something across page types, for different readers, is not
the duplication AGENTS.md guards against.

### The fix: four page types, each with a fixed shape

| Type | Answers | Shape | Ours today |
|---|---|---|---|
| **Quickstart** | "Get me to a result" | One dataset from `read_csv` to a saved PNG. The finished chart on top; each step adds to the same chart; ends with "You should now have…" | five disconnected tastes |
| **Guide** | "How do I do this job?" | Title as a verb phrase, outcome subtitle. Choose (tabs and a trade-off table). Before you start (data shown as a table). Numbered imperative steps that build one chart. Check your chart, and what to do if it's wrong. Optional steps folded. Next. | absent |
| **Concept** | "How does this work?" | Lifecycle in numbered sentences, a diagram, the object model, what's automatic and what you can change | "How it works" is close; Looks and Data are half concept |
| **Reference** | "What exactly does this take?" | Generated two-column pages (§3.1) | close; keep docstrings terse |

**Guide sentences:**

- second person and imperative;
- a purpose clause on every action ("Set `stack=True` to show each month's
  total");
- a reason wherever a reader might do otherwise ("Aggregate first:
  `bar()` draws every row, so repeated months would draw twice");
- a parameter named with what it does here, then linked.

**One cast of datasets.** Stripe always sells the same $20 T-shirt. Pick three
to five real, openly licensed datasets (the README already uses vega-datasets'
`global-temp`): monthly weather by city, sales by region and month, penguins
or cars for relationships, a long timeline for animation. Give each a page
showing it as a table, and reuse them across every guide. Readers learn the
data once and then watch charts change.

### A job-first sidebar for a charting library

```
Get started      Install · Your first chart (quickstart) · Where you work: Jupyter, VS Code, Colab
                 · Choose a chart for your question
Draw your data   Compare categories · Show change over time · Show how values are spread
                 · Show how two measures relate · Show parts of a whole · Compare groups
                 (group=, stack=, facet=) · Put values on a map · Animate over time
Make it ready    Change the look · Choose colours · Add titles, labels and notes
                 · Size it for slides, reports or the web
Go further       Edit the options a template wrote · Use an ECharts example
                 · Write a formatter in JavaScript · Build a chart from options
Share it         Save as an image · Make a GIF or video · Put it in a web page or app
                 · Use it in a report or paper
Concepts         How a chart is built · How looks work · How data reaches the browser
Help             Troubleshooting · Coming from plotly / matplotlib / Altair
Reference · Options (ECharts) · Gallery · Playground
```

The current ten pages fold into this: Templates splits across "Draw your data",
Looks becomes "Change the look" plus a concept page, Exporting becomes three
"Share it" guides, and How it works stays a concept page.

### A guide, sketched: "Compare groups side by side"

```
Compare groups side by side
Draw one series per group, then stack them or split them into panels.

[the finished faceted chart, live]

Choose how to compare           ┌────────────┬────────────────────┬──────────────────────────┐
                                │ Side by side │ Stacked          │ Small multiples          │
                                │ exact values │ totals and parts │ patterns in each group   │
                                │ group=       │ stack=True       │ facet=                   │
                                └────────────┴────────────────────┴──────────────────────────┘
Before you start
  You need long data: one row per month and region. [the sales table, 5 rows]
  If yours is wide (a column per region), melt it first: df.melt(...)

1 Draw a series per region
  Pass the region column as group= to draw one series for each of its values…
2 Stack them to show totals
  Set stack=True to pile the series, so each bar's height is the month's total…
3 Split them into panels
  Use facet="region" when the regions differ in size and stacking hides the small ones…

Check your chart
  You should see three panels on the same y scale. If one panel's bars look like
  totals, a month repeats in that region: aggregate first with groupby(...).sum().

Optional: Label every bar · Order the panels · Save it for a report
Next: Show change over time · Choose colours
```

### What to change in the rules

- **AGENTS.md "Where knowledge goes":** keep "a guide links to a parameter"
  but allow the guide to say in one clause what the parameter does *for this
  task*. The full meaning stays in the docstring. Today's wording pushes
  guides to say nothing.
- **Add the four page types and the guide shape** to AGENTS.md §6 next to the
  docstring rules, and the sentence rules from §0 below.
- **A guide is not done until it ends in a checkable result** and says what
  to do when the result is wrong.

The other sections of this review (layout, landing page, ECharts hosting) still
apply, but they are surface. Without this change, a Supabase layout would hold
pages that still describe the library instead of teaching the job.

---

## 0. The thesis: teach, don't sell

Every page tells the reader how to do something. Only the landing page may sell,
and even there every chart shows the code that made it.

Supabase's reference reads this way: a section opens with what the call does
and its limits ("By default, Supabase projects return a maximum of 1,000
rows"), never with why it is good. Rules for us:

1. **Open with the task and the call.** "To save a chart as a PNG, call
   `chart.save("chart.png")`." Not "Exports in every format you need."
2. **Name pages and sidebar entries as tasks:** "Save as an image", "Change
   the look", "Draw groups as separate series". Not "Exporting", "Looks".
3. **No adjectives about ourselves.** Words like designed, finished,
   beautiful, powerful, seamless, effortless, just, simply, in one line. Say
   what happens instead: "the title, legend and plot are spaced so none
   overlaps" in place of "a finished chart".
4. **Show every claim.** A sentence that says something works is followed by
   an example that runs, or a link to one.
5. **State limits where they bite.** Templates never aggregate; ink takes
   three series; SVG maps are unsupported; exports need a browser
   (`install_browser()` on Colab). A limit is help, not a weakness.
6. **Numbers over words:** "about 12 KB per chart", "0.7 s per PNG once the
   browser is open".
7. **No comparisons with other libraries,** except in "Coming from plotly /
   matplotlib / Altair" pages, which are how-tos: their call, our call.
8. **Describe looks by what you see:** "serif headline, navy and brick on
   warm paper", not "clean and modern".

Where the copy sells today (most of it is already plain):

| Where | Today | Instead |
|---|---|---|
| Landing h1 | "Charts that look designed." | allowed here, but see §6 |
| Introduction | "a finished chart in one line … notecharts handles the data, the fonts, the looks and the exports" | "`bar(df, x="month", y="sales")` draws a bar chart in the notebook. Titles, legends and axes are placed for you; every one is an option you can change." |
| Introduction | "What comes with it" feature cards | "What do you want to do?" task list (§3.5) |
| Quickstart description | "to a finished chart" | "Draw a DataFrame, change its look, save it." |
| Looks description | "each designed for where the chart ends up" | "Pick a look for where the chart goes: a notebook, a report, a paper, slides." |
| Docstrings, `theme` entry (×11) | `"light"`: "clean and modern, like a product dashboard" | "sans-serif type, light grid, vivid colours, rounded bars on white" |

**Checked, not remembered.** PLAN.md already plans Vale. A short rule (or a
check in `tests/test_site.py`) that fails on the word list in rule 3 outside
`src/pages/index.astro` keeps the thesis true. Once agreed, it belongs in
AGENTS.md §6 next to the docstring rules.

---

## 1. What makes Supabase's reference work

**One scroll per library.** The whole Python client is a single long page.
Each method is a section with its own URL (`/reference/python/select`); the
address bar follows the scroll, and a sidebar link jumps within the page.
Reading the reference is scrolling through it, and Ctrl-F searches all of it.

**The sidebar names tasks, not functions.** "Fetch data", "Insert data",
"Column is equal to a value", "Sign in a user through OTP". The function name
appears only in the section body. Groups follow product areas (Database, Auth,
Edge Functions, Realtime, Storage), and long families fold
("Using filters" opens 20 filters).

**Every section has two columns.**

- Left: a few bulleted notes (limits, what it combines with, gotchas), then
  Parameters: name, a REQUIRED/OPTIONAL badge, the type, one or two lines.
  An object parameter folds its fields behind a "Details" disclosure.
- Right, sticky: a row of named example chips ("Getting your data",
  "Selecting specific columns", "Querying JSON data", up to 13 per method),
  the code, then two collapsed panels: **Data source** (the table's schema and
  rows) and **Response** (the JSON it returns).

So every example is complete: input, code and output, side by side with the
parameters it uses. Nothing has to be imagined.

**The section title sticks** to the top while you read its parameters, so you
never lose which method you are in.

**The same structure in every language**, switched from a header menu
(JavaScript, Flutter, Swift, Python, C#, Kotlin).

**Guides are a different layout,** built for reading:

- breadcrumb, title, one-line description, "Updated" date;
- example data shown as a rendered **table**, with a `Data | SQL` tab for the
  code that makes it;
- code in synced language tabs (SQL, JavaScript, Dart, Swift, Kotlin, Python);
- a right rail with a video, "Is this helpful?" (✓ / ✗), AI tools
  (connect your agent, ask ChatGPT, ask Claude, copy as Markdown) and
  "On this page".

**The home page routes, it doesn't sell:** an "Agent prompt | CLI" box to copy,
"Connect a framework" (a grid of 20 logos, each a quickstart), then product
cards. A global "Ask AI" button sits in the header.

**Tone:** dense, quiet, small type, one accent colour. Short notes, not
paragraphs.

---

## 2. Where ours stands

What is already good, and in places better than Supabase:

- every example runs at build, and charts are live on the page;
- "Open in playground" runs any example in the browser;
- the reference is generated from the docstrings, so it can't drift;
- Copy Markdown / Open in ChatGPT or Claude, llms.txt, `.md` pages;
- the landing page: a strong hero chart and a recipe gallery that looks designed.

What makes the docs feel unfinished:

1. **The docs pages don't look like the landing page.** The landing page is
   designed; the docs are Fumadocs as it comes, with our colours. The jump is
   obvious, and the README promises "a carefully designed look".
2. **Reference pages are docstrings in one column.** On `bar()`:
   - the signature is a 17-line wall, and the `theme` line runs off the
     right edge;
   - fourteen parameters come before the first chart, about three screens
     down;
   - the six style keywords (`title` … `options`) are written out in full on
     all eight templates, the nine-look list included: the same 40 lines,
     eight times;
   - examples stack code above a full-width chart, one after another, with
     their captions as loose sentences between them.
3. **Charts are blank boxes at first.** A chart's card shows empty for a
   moment after it scrolls into view, then draws. Over a page of eight that
   reads as broken.
4. **The guides are few and thin.** Ten pages of 30–100 lines. PLAN.md §5
   planned about 35; missing are, among others, troubleshooting, Colab and
   VS Code setup, the widget, the pandas backend, animation and timelines,
   maps and GeoJSON, 3D, fonts, `from_js`, performance and "coming from
   plotly / matplotlib / Altair".
5. **No visual index.** For a charting library the first question is "can it
   draw this?". There is no gallery, look browser or palette browser in the
   docs (all planned, none built), and the sidebar is text only.
6. **The reader never sees the data.** Examples build a DataFrame in code, but
   the shape of the data (long or wide, one row per what) is the main thing
   people get wrong with templates, and it is never shown as a table.
7. **No feedback, no dates, no breadcrumbs.**

---

## 3. Supabase's ideas, translated for a charting library

The right column is the key. For Supabase it holds input, code and output. For
us the output is a chart, which is better than JSON: it is the thing itself.

### 3.1 Reference: two columns, examples beside parameters

```
┌ bar() ──────────────────────────── (sticky) ┐
│ Draw bars that compare a value     │ [Basic] [Side by side] [Stacked]     │
│ across categories.                 │ [Sideways] [Labels] [Faceted]        │
│                                    │ ┌ code ─────────────────────────┐   │
│ • Nothing is summed or averaged:   │ │ bar(week, x="day", y="sales") │   │
│   aggregate repeated rows first.   │ └───────────────────────────────┘   │
│ • Works with group=, stack=, facet=│ ┌ chart (live) ──────────────────┐  │
│                                    │ │  ▇ ▇▇ ▇                        │  │
│ bar(data, x, y, *, group, stack,   │ └────────────────────────────────┘  │
│     horizontal, facet, …style)     │ light dark editorial academic ink … │
│                                    │ ▸ Data          (the DataFrame)     │
│ Parameters                         │ ▸ ECharts options (to_python())     │
│  data   DataFrame · dict · None    │ Run ▸  Open in playground  Copy     │
│  y      str · list · dict          │                                      │
│  stack  bool = False   ◂ Stacked   │                                      │
│  ▸ Style keywords: title, theme,   │                                      │
│    palette, width, height, options │                                      │
└────────────────────────────────────┴──────────────────────────────────────┘
```

- **Named example chips.** The docstrings already caption every example
  ("Two series side by side, then stacked into totals:"). A short chip label
  per example is the one new thing the docstring needs (or the generator
  takes the caption's first words).
- **The chart is the response.** Below it, two folded panels like Supabase's:
  - **Data**: the example's DataFrame rendered as a table (first rows);
  - **ECharts options**: what `to_python()` prints, each key linked to the
    ECharts option docs. This teaches the ECharts underneath, which no other
    Python charting docs do.
- **Parameters point at their example.** A parameter that has one gets a small
  link ("◂ Stacked") that selects that chip. Hovering it, optionally, flashes
  the chip.
- **Shared style keywords fold into one disclosure** (Supabase's "Details")
  that links to a single section on the Chart page. 40 repeated lines become
  one row. The docstrings keep their full text; only the page folds it.
- **A short signature.** One line, with `theme` written as `Look` and the
  style keywords as `…style`, each linked. The full signature stays one click
  away.
- **Literal choices as chips** (`"light"`, `"dark"`, …), and for `theme` and
  `palette`, small swatches instead of a list of names.
- **A look switcher on every example**: the chip row re-draws the same payload
  in another look (payloads per look built at build time). This is the
  library's main selling point, made touchable on every chart.

On narrow screens the right column drops below each section, as Supabase's
does.

### 3.2 Reference: one scroll per group, URL in step

Supabase puts the whole client on one page. Our reference is 30 pages, 3.2 MB
of HTML in all, mostly chart payloads; `bar()` alone is 232 KB. One page for
everything would be too heavy as built today.

Proposal: one page per sidebar group (Chart, Templates, Looks and colour,
Code, Files and types), with each entry's URL kept (`/docs/reference/bar`
scrolls to it), the address bar following the scroll, and payloads fetched as
JSON when a chart nears the viewport instead of being inlined. The `.md`
page per entry, which agents and llms.txt use, stays.

Worth doing only after 3.1; 3.1 delivers most of the gain.

### 3.3 Sidebar: say what it does

Function names are already meaningful for templates (`bar()`, `line()`), so
keep them, but follow Supabase where names hide the task:

| Today | Proposed |
|---|---|
| `Chart.to_image()` | Export an image · `to_image()` |
| `Chart.to_video()` | Record a video · `to_video()` |
| `Chart.save()` | Save to a file · `save()` |
| `Chart.to_python()` | Print as Python · `to_python()` |
| `Chart.with_options()` | Copy with changes · `with_options()` |
| `from_js()` | Convert a JS example · `from_js()` |
| `JS` | Write JavaScript in options · `JS` |

And give templates a 16 px thumbnail of their form in the sidebar: a charting
library's navigation can be visual.

### 3.4 Guides: show the data, sync the tabs

- **Data tables.** Every guide example whose data matters gets Supabase's
  `Data | Code` tabs: the DataFrame as a table, with the code that builds it
  behind the second tab. The "Naming the data" and "group=" sections of
  Templates would explain themselves.
- **Synced tabs, our own kinds:**
  - `pandas | polars`, remembered across the site;
  - `Template | Chart(options)`: the same chart both ways. This is the
    library's two-level design shown in one click, and the best bridge from
    templates to ECharts.
- **Rail:** "Is this helpful?" (a prefilled GitHub issue, no server), the AI
  tools (we have them, but at the top; move them to the rail as Supabase
  does), "Updated" from git, and a breadcrumb.

### 3.5 Docs home (`/docs`): a router, not a tour

Supabase keeps its marketing at `/` and makes `/docs` a page that only routes.
Our Introduction is a feature tour; make it a router:

- **A copy box with two tabs:** `pip install notecharts` and **Agent prompt**,
  which installs and uses `skills/notecharts`.
- **"Where you work":** Jupyter, VS Code, Colab, JupyterLab, a script
  (`save()`), a web app (`to_html()`, `to_js()`). Each is a short page with
  setup, quirks, and how the chart shows.
- **"What do you want to do?":** task links in the reader's words. Draw a
  DataFrame. Change the look. Change one detail (an axis name, a label).
  Use an ECharts example. Save a PNG, SVG or GIF. Put a chart in a web app.
- **"What you can draw":** chart forms as thumbnails (bars, lines, scatter,
  distributions, heatmaps, parts of a whole, maps, 3D, timelines, custom),
  each linking to a gallery filter.

### 3.6 No blank boxes

Build a static SVG poster of every example at build time
(`to_image("svg")`, already in the pipeline's reach) and show it in the
card until ECharts draws. It also gives gallery thumbnails, sidebar icons and
Open Graph images from one source. The page never shows an empty card, and
CLS stays 0.

---

## 4. Where we can beat Supabase

1. **The output is the thing.** A live chart in every example, in any look,
   one click from running.
2. **The ECharts behind every chart,** folded under it and linked to ECharts'
   docs. Readers learn ECharts as they read notecharts.
3. **Runnable everywhere.** Supabase's examples can't run on the page; ours
   can, with Run in place (Pyodide) as well as Open in playground.
4. **An ECharts option browser in Python.** `option.pyi` holds ECharts' whole
   option documentation. A searchable "Options" section (`series.label.position`
   → its doc, its type, a Python example) would make the site the place
   Python users read ECharts' options.
5. **Visual navigation:** thumbnails in the sidebar, a gallery and a look
   browser, where Supabase can only use words.

---

## 5. The landing page (`/`)

The one page allowed to sell. It should still sell by showing: every chart on
it has its code one click away, and nothing on it is drawn by a recipe while
the text implies one line.

### What is wrong today

- **The hero chart can't be traced.** A neon stacked area on near black, with
  no code beside it. The sample code further down draws a different, plain
  bar chart. A reader can't tell how to get the hero.
- **The promise and the proof don't match.** "One call, a finished chart"
  sits above a gallery of recipes that are 30–80 lines of options each.
  Both are true, but put together they suggest one call made the parliament
  chart.
- **The feature cards say little.** "Nine designed looks, with type, spacing,
  axes and colour decided" is the kind of sentence §0 retires.
- **The library's best trick is hidden.** One call redrawn in nine looks is
  the clearest thing notecharts does, and the landing page doesn't show it.

### Proposed structure

```
┌───────────────────────────────────────────────────────────────────────────┐
│ Interactive ECharts charts from a       ┌ code ────────────────────────┐ │
│ DataFrame, in your notebook.            │ bar(temps, x="year",         │ │
│                                         │     y="temp", theme="ink")   │ │
│ [pip install notecharts | Agent prompt] ├ chart (live) ────────────────┤ │
│ [Read the quickstart]  [Try it in the   │  ▁▂▁▃▂▄▅▆▇█                  │ │
│                         browser]        └──────────────────────────────┘ │
│                                          light dark editorial academic   │
│                                          ink studio echarts   ◂ chips    │
├───────────────────────────────────────────────────────────────────────────┤
│ Three ways in, one Chart                                                  │
│  bar(df, x, y)       │  Chart({...options})     │  df.plot.bar()          │
│  thumbnail           │  thumbnail               │  thumbnail              │
├───────────────────────────────────────────────────────────────────────────┤
│ What bar() wrote:  bar(df, …)   →   chart.to_python()  (plain ECharts)    │
├───────────────────────────────────────────────────────────────────────────┤
│ Where it runs      Jupyter · VS Code · Colab · scripts · web pages        │
│ What it saves      PNG · SVG · JPEG · GIF · MP4 · WebP · HTML (real files)│
├───────────────────────────────────────────────────────────────────────────┤
│ Gallery: recipes, each labelled "Chart(options), 42 lines · Open code"    │
├───────────────────────────────────────────────────────────────────────────┤
│ Install · Docs · Reference · Gallery · GitHub · licence and trademarks    │
└───────────────────────────────────────────────────────────────────────────┘
```

1. **Hero: code and chart as one object, with look chips.** Use the README's
   real-data temperature chart, so the README and the site open on the same
   thing. Clicking a look redraws the chart and rewrites `theme=` in the
   code. That shows the value in one click and also teaches the keyword.
   Payloads per look are built at build time, with no Python on the page.
   The h1 can be a little bold here, but it should be a fact: what it is,
   where it runs.
2. **Three ways in.** Template, `Chart(options)` and the pandas backend side
   by side, each with its call and a small chart. This answers "do I have to
   learn ECharts?" (no, and yes when you want to).
3. **What `bar()` wrote.** The template call next to its `to_python()`
   output. This shows the ladder from templates to ECharts, the idea the rest
   of the site depends on.
4. **Where it runs and what it saves,** as facts with real artefacts: the
   SVG, the GIF and the offline HTML from the hero chart, downloadable.
5. **Gallery,** labelled honestly ("`Chart(options)`, 42 lines"), each with
   Open code and Run. More forms than today's four, and a link to the full
   gallery.
6. **No feature cards.** Sections 2–4 replace them by showing instead of
   claiming.

Keep the brand palette and dark hero card; the design quality is already the
landing page's strength.

---

## 6. How much of ECharts to host

ECharts' documentation (`apache/echarts-doc`) and examples
(`apache/echarts-examples`, about 300 TypeScript examples) are both
Apache-2.0. Hosting adapted copies is allowed with attribution and a NOTICE.
The names "Apache ECharts" and "ECharts" are trademarks, so nothing may
suggest that the project endorses us. The question is what is worth hosting.

What a Python reader hits on ECharts' site:

- **Option docs** (`option.html`): a tree in JavaScript syntax, with a "Try
  it" preview. Thorough, but every example is JS, and the reader translates
  each key path to nested dicts in their head.
- **Examples:** a grid of 300+ thumbnails by chart type. Each opens a JS
  editor. Many examples load data with `$.get`, use `setInterval`, events or
  `echarts.graphic` calls. `from_js()` keeps only the first `setOption`, so
  those won't convert as they are.
- **Handbook** (concepts: dataset, encode, visualMap, coordinate systems) and
  **API** (instance methods, events): JS-centred.

| Part | Decision | Why |
|---|---|---|
| **Option reference** | **Host it, generated, in Python syntax** | Users need it constantly, and we already download its source (`option.json`) for `option.pyi` |
| **Examples** | **Host a converted, verified subset; link to the rest** | All 300 won't convert; a broken example teaches less than a link |
| **Handbook** | **Write our own short concept guides; link to theirs** | The concepts are few, and they need Python framing |
| **API, events** | **Link only** | JS instance methods don't apply; the widget's clicks have our own page |

### 6.1 Option reference: a Python lens on ECharts' own docs

A generated section, `/docs/options/…`, one page per component and series type
(about 60), built from the same `option.json` that `scripts/generate_option.py`
already reads, at the ECharts version pinned in `_assets.py`:

- **The key path as Python:** `{"series": [{"type": "bar", "label": {"position": …}}]}`
  with a copy button, not `series-bar.label.position`;
- **ECharts' text:** type, default, allowed values as chips, and the
  description;
- **A Python example** where the entry has one, through the `_code` printer
  where the JS parses as a literal, else left as JS and marked as JS;
- **"Try it":** opens the playground with a small chart using that key;
- **"On echarts.apache.org ↗"** on every entry, plus a line per page: "From
  the Apache ECharts documentation, Apache License 2.0."

Search needs a separate index (or a scoped tab in ⌘K) so that ten thousand
option keys don't bury the guides. Because it's generated, upkeep is one
command on an ECharts upgrade. This also covers §4.4 of the review.

### 6.2 Examples: verified conversions

At build, run `from_js()` on every example in `echarts-examples` and keep only
those that convert, draw without error and don't fetch data. Each kept
example gets its Python code, its chart, "Open in playground" and "Original ↗".
Before committing to the feature, measure the conversion rate once: if fewer
than about a third convert, it is not worth a section, and the effort goes into
our own gallery instead.

Two cheaper wins first:

- **"Paste an ECharts example"** in the playground: paste JS, get Python. The
  page's own browser can run the sandboxed conversion that `from_js()` does
  headlessly.
- **Deep links** from every guide and reference entry to the matching ECharts
  example ("bar race", "calendar heatmap").

Our own gallery (from `examples/` and the skill's recipes) stays the main one:
it shows notecharts' looks and templates, which ECharts' examples can't.

### 6.3 Concept guides instead of the handbook

Eight to ten short guides, in Python, each linking to the handbook chapter
for depth. Dataset and encode. Axis types. visualMap. Tooltips and formatters
(`JS`). dataZoom. Timeline and animation. Rich text labels. Graphic elements.
Matrix layouts. Maps.

---

## 7. Order of work

| # | Change | Why first | Size |
|---|---|---|---|
| 1 | Two-column reference entry: example chips, chart, Data and Options panels, folded style keywords, short signature (3.1) | The reference is where users live; most of the gap is here | L |
| 2 | SVG posters for every example (3.6) | Fixes the blank boxes; feeds 4 and 5 | M |
| 3 | `Data \| Code` and `Template \| Chart(options)` tabs in guides; rail with feedback, dates, breadcrumbs (3.4) | Cheap, and fixes the biggest teaching gap | M |
| 4 | Gallery from `examples/`, look browser, palette browser | "Can it draw this?" answered visually | M |
| 5 | Missing guides, troubleshooting and "where you work" first (§2.4, 3.5) | Content depth is what Supabase is really known for | L, ongoing |
| 0 | Agree the page types, guide shape, sentence rules and dataset cast; write them into AGENTS.md | Every later page is written under them | S |
| 0a | Rewrite the quickstart as one job; write two guides in the new shape ("Compare groups side by side", "Save as an image") as the pattern | Proves the shape before the rest is rewritten | M |
| 0b | Move the sidebar to jobs; fold the ten pages into it; rewrite the selling lines (§0 table) and add the word-list check | The deep fix | L, ongoing |
| 6 | Docs home as a router: copy box, environments, tasks, chart forms (3.5) | Routes readers to 4 and 5 | S |
| 7 | Landing page: code-and-chart hero with look chips, three ways in, honest gallery labels (§5) | Needs per-look payloads from 1 | M |
| 8 | Task-named sidebar, template thumbnails (3.3) | Small, once 2 exists | S |
| 9 | Option reference in Python syntax, from `option.json` (§6.1) | The most-used ECharts docs, cheap to generate | L |
| 10 | "Paste an ECharts example" in the playground; measure `from_js` across the examples repo (§6.2) | Decides whether 11 is worth it | S |
| 11 | Concept guides; verified example conversions if 10 says yes (§6.2–6.3) | Content | L |
| 12 | One scroll per reference group, lazy payloads (3.2) | A nicety after 1 | M |

Each needs the custom reference layout to sit inside Fumadocs' page shell
(the `full` page width, our own two-column component). That is the main
engineering decision: one owned layout for reference pages, with guides kept
on Fumadocs' standard page.
