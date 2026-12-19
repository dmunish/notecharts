# The docs against Supabase's: review and proposals

Studied 2026-12-18: our site as deployed (`dmunish.github.io/notecharts`), its
sources in `docs/`, Supabase's Python reference
(`supabase.com/docs/reference/python`), its guides and its docs home, and
ECharts' own option docs and examples (`echarts.apache.org`), and Stripe's docs
(`docs.stripe.com`): the home page, "Accept a payment", the Checkout quickstart,
"How Checkout works" and the API reference. Added 2026-12-19: four direct
competitors, Altair, Chart.js, Bokeh and Plotly (§8); ECharts' handbook and
feature page, and a plan for a "Why notecharts" page (§9, §10). The site tree
that all of this adds up to is §11; it supersedes the sketch under "A
job-first sidebar". Design guidelines for every page are §12.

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
| 0c | Name "options" once and define it; drop "ECharts" as its adjective (§8.1) | Every page uses the word | S |
| 0d | Concept page "A chart is a dict": skeleton, who wins, three ways to change one, the same change written four ways (§8.2) | The bridge every competitor found it needed | M |
| 14 | "Reading the ECharts docs in Python" page (§9.1) | The gap ECharts' own docs leave, and only we can fill | S |
| 15 | "Why notecharts" page, its numbers generated at build (§10) | Needs the landing's components and 0c's wording | M |
| 13 | Gallery entries link to their guide and reference; "what to try" on the first chart; recap at the end of the quickstart; "New in" badges (§8.3) | Cheap, borrowed from all four | S |

Each needs the custom reference layout to sit inside Fumadocs' page shell
(the `full` page width, our own two-column component). That is the main
engineering decision: one owned layout for reference pages, with guides kept
on Fumadocs' standard page.

---

## 8. Direct competitors: Altair, Chart.js, Bokeh, Plotly

Studied 2026-12-19: each site's home page, getting-started path, one guide or
chart page, gallery and reference index. Plotly's Express overview was too
large to fetch; Bokeh was read in a browser.

Stripe and Supabase showed how good docs walk a reader through a job. These
four show what readers of *charting* docs are used to, and where each of them
falls short in a way we can avoid.

### What each does

**Plotly** (`plotly.com/python`)
- **Home:** one section per chart family (Fundamentals, Basic, Statistical,
  Scientific, Financial, Maps, ...), each a grid of thumbnails titled by chart
  name. "Can it draw this?" is answered before any text.
- **Chart pages** are named by form ("Bar Charts"), open with "How to make Bar
  Charts in Python with Plotly", and run high-level first: `px.bar`, then
  `graph_objects` lower down. This is our template-then-`Chart(options)` order.
- **The core idea is named and defined in one sentence:** figures are "trees
  with named nodes called attributes". The figure-structure page gives the
  three top-level keys (`data`, `layout`, `frames`) and a path grammar
  (`layout.annotations[].text`, `data[type=scatter].name`).
- **The bridge from high level to the tree is shown, not told:** `print(fig)`
  after a `px` call prints the full figure, followed by the rule that maps one
  to the other ("a separate trace for each column").
- **One precedence sentence:** missing attributes come from the template, then
  from the JavaScript defaults.
- **The same change, five spellings:** one title-font change written as five
  equivalent `update_layout` calls, and one figure as a dict, a `go.Figure`
  and `to_dict()`. The best teaching device on any of the four sites.
- **"Recommended":** the docs say which way to take ("the recommended
  entry-point").
- **Built-in datasets:** `px.data.gapminder()`, `tips()`, `iris()`.
- **Weak:** the Dash and Plotly Cloud upsell on every page ("effortlessly
  style & publish apps..."), a boilerplate banner, and the same thing called
  attributes, properties, keys and nodes.

**Chart.js** (`chartjs.org/docs`)
- **The config is introduced as a skeleton,** `{type, data, options,
  plugins}`, with one short subsection per key. The reader sees the whole
  shape before any detail.
- **Option resolution is written out:** for each context (chart, dataset,
  element, scale, plugin), the exact chain of places a value is looked up.
  Each chart page then lists *where* an option can be set before its table.
- **Option tables** have Type, Scriptable (can be a function), Indexable (can
  be a list) and Default columns.
- **Getting started:** one copy-paste block, then "Let's break this code
  down", repeating it piece by piece. The step-by-step guide grows one chart,
  with a screenshot after each step.
- **Gotcha callouts:** "Borders are filled, not stroked."
- **Weak:** the home page leads with GitHub stars and npm downloads; the
  tutorial needs a vendor's demo token; samples hide boilerplate, so they
  can't be copied.

**Altair** (`altair-viz.github.io`)
- **Home:** about 23 chart thumbnails before any text, then four cards
  (Getting Started, User Guide, Examples, API).
- **Example first, concept after:** the overview shows a chart, then explains
  "declaring links between data columns and visual encoding channels".
- **A fixed dataset cast** (`altair.datasets`: cars, population, Seattle
  weather), as ours now is.
- **Gallery** by chart family, "new" pills on recent examples, and on each
  example "Learn more in these related doc sections".
- **Candid limits:** default types "are by no means always the correct choice!"
- **Two syntaxes side by side** (method and attribute), with the reason one
  is preferred.
- **Weak:** the reference is a 180k-character alphabetical wall of schema
  classes; and the Vega-Lite spec under every chart is never defined for a
  newcomer, the same gap as our "ECharts options".

**Bokeh** (`docs.bokeh.org`)
- **Home is a router by experience:** "If you are new to Bokeh", "If you have
  some basic knowledge", "If you need more advanced information", each with
  two or three links.
- **First steps:** nine numbered pages. The first page has numbered
  instructions, each argument with its purpose ("`line_width`: define the line
  width (in pixels, optional)"), then "This is what the completed code ...
  should look like", then a **Recap** listing the steps the reader just did.
- **It tells the reader what to try on the first chart:** "Use the box zoom
  tool to zoom into an area of your plot", one line per tool.
- **Shorthand and explicit form together:** "`x_range=fruits` is a convenient
  shorthand for creating a FactorRange", with the explicit version and when
  you'd need it.
- **Guide pages open with when to use the form:** "Bar charts are useful when
  there is one value to plot for each category."
- **Weak:** toy data (fruits, `[6, 7, 2, 4, 5]`), "With just a few lines of
  Python code, Bokeh enables you...", first-steps pages named after features
  ("Vectorizing glyph properties"), and the real tutorial in a separate repo.

### What none of them does

- **Imperative, job-named steps.** All four use noun headings ("Bar Charts",
  "Encodings", "Option resolution"); only Bokeh's first steps number their
  instructions. Stripe's shape is still unclaimed among charting libraries.
- **Show the data.** Plotly prints DataFrames on two pages; nobody shows the
  table before the chart as a habit.
- **Code and chart side by side** with the data, in every look, light and
  dark.
- **A reference that is both complete and readable.** Altair's is a wall,
  Plotly's a bare link list, Chart.js has no nested-path reference. §6.1 would
  be the first.

### 8.1 Take: name the thing once, then use one word

The four confirm the worry about "ECharts options". Plotly names its tree
("figure", "attributes") and defines it in one sentence on a Fundamentals
page; Altair never defines Vega-Lite's spec, and it's the weakest part of its
onboarding. Plotly's own weakness is drifting between four words for one
thing.

The word "options" can't go: it is in the API (`Chart(options)`,
`chart.options`, `options=`). What readers lack is its definition, and
"ECharts" in front of it adds a name they don't know yet. So:

- **Define it once,** in the quickstart where `to_python()` first prints it,
  and on the concept page (8.2): "A chart's options are one dict that says
  everything it draws: its axes, its series, its legend. The keys are
  ECharts', listed in the ECharts option docs."
- **Then say "options" or "the options dict", nothing else.** Not config,
  spec, settings (settings are `theme`, `width` and the rest) or attributes.
- **Use "ECharts" only where it points somewhere:** the docs a key is looked
  up in, or the example gallery a dict is copied from. "Built from ECharts
  options" becomes "Each one is a single options dict".

### 8.2 Take: a concept page on the options dict

Plotly's figure-structure page and Chart.js's configuration page solve the
problem our templates create: a reader starts high level and must cross to
the dict. Ours (`how-it-works.mdx`) describes the pipeline instead. A concept
page, "A chart is a dict", in the order a reader needs it:

1. **The skeleton,** as Chart.js does it: a dict with `title`, `legend`,
   `xAxis`, `yAxis`, `series`, `dataset`, one line each, drawn as a labelled
   diagram of a chart.
2. **The bridge,** as Plotly does it: `line(...)`, then `to_python()`
   printing what it wrote, and the rule that maps one to the other (one series
   per `y` column, the data in `dataset`).
3. **Who wins,** in one sentence and a three-row table: `options=` over what
   the template built, which overrides the look; a `"series"` dict applies to
   every series.
4. **The same change, written four ways:** `options={"yAxis": {"name":
   "°C"}}` on the template; `chart.options["yAxis"]["name"] = "°C"`;
   `chart.with_options({...})`; and inside `Chart({...})`. Then which to use
   when, with one marked as the usual choice.
5. **Finding a key:** the ECharts option docs, the editor's completion from
   `Option`, and `OptionWarning` for typos.

### 8.3 Smaller takes

- **Tell the reader what to try on the first chart** (Bokeh): in the
  quickstart, hover for the tooltip, drag the zoom bar, click a legend item to
  hide a series, the toolbox's save button.
- **End the quickstart with a recap** (Bokeh): the steps just done, one line
  each, before "Check your result".
- **Gallery entries link back** to the guide and reference that explain them
  (Altair).
- **Say which way is usual** (Plotly's "recommended") wherever we show two
  ways, such as template and `Chart(options)`.
- **Gotcha lines** where a reader will trip (Chart.js, Altair): "Unknown keys
  pass quietly: a typo close to a real key warns, a wrong one draws nothing."
- **"New in 0.x" badges** on guide sections and reference entries (Plotly,
  Altair).
- **Option reference columns** (§6.1): "can be a JS function" and "can be a
  list", after Chart.js's Scriptable and Indexable.
- **Not taken:** popularity numbers on the home page (Chart.js), product
  upsell (Plotly), a built-in dataset module. `px.data` is convenient, but it
  is API surface for docs' sake; reading the cast from jsDelivr teaches
  `read_csv`, which the reader needs anyway.

---

## 9. ECharts' own docs: the handbook and the feature page

Studied 2026-12-19: the handbook's Get Started, Chart Container, Dataset,
Style and Basic Bar pages, its sidebar, and `echarts.apache.org/en/feature.html`.

**The handbook**
- **Sidebar:** Get Started; Basics (download, import, help, what's new and
  migration nested inside); Concepts (Chart Container, Style, Dataset, Data
  Transform, Axis, Visual Mapping, Legend, Event and Action); How To Guides
  (chart types, from Basic Bar to Waterfall, then custom series, SSR, dynamic
  data, rich text, animation, interaction); Best Practices (Canvas vs. SVG,
  Aria, Security).
- **Get Started** is one script tag from jsDelivr, a fixed 600 × 400 div, and
  a bar chart with `echarts.init` and `setOption`. It warns "the page will
  appear blank. But don't worry", the troubleshooting line at the moment it's
  needed.
- **`option` is never defined.** It appears first as a variable after the
  comment "Specify the configuration items and data for the chart". Readers
  reach the option reference through an "[Option]" link under each chart
  page's intro. ECharts' own users meet the word cold, as ours do (§8.1).
- **Chart-type pages build up:** Basic Bar runs Simple Example, Multi-series,
  Customized, each with a live example and an "edit" link to the examples
  editor. That is our guide shape, minus the job.
- **Concept pages start from problems:** Chart Container is a list of
  scenarios (a fixed size, a resizing container, dispose and rebuild). Dataset
  opens with why `dataset` beats `series.data`, shows the drawback first, then
  the fix, then a Q&A.
- **Weak:** non-native English ("The dimension can have their name to display
  in the chart"), pages still citing ECharts 3 and 4 syntax as current, a
  doubled `##` in a reference link. And everything is JavaScript.

**The feature page**
- Eleven H2 sections in order: chart types, data formats (`dataset`/`encode`,
  TypedArray), large data (incremental rendering, streaming), mobile, renderers
  and platforms, interaction, multi-dimensional data, dynamic data, effects,
  3D with GL, accessibility (WAI-ARIA from the options).
- Each is one or two paragraphs. Only two have pictures, unlabelled JPG
  screenshots. No live chart, no code, no number beyond version numbers
  ("millions of data points" is the only figure).
- **Works:** each feature names its mechanism (incremental rendering,
  `encode`, WAI-ARIA) and links to the option that does it.
- **Doesn't:** no measurements, so no claim can be checked; adjectives fill
  the gaps ("eye-catching", "intuitive", "simple"); it still cites IE9 and
  ECharts 4 while the site ships 6.

### 9.1 Take: the page only we can write, "Read the ECharts docs in Python"

The handbook and the option reference are JavaScript, and nothing tells a
Python reader how to read them. Every gap is something notecharts already
handles; it is undocumented in one place:

| In the ECharts docs | In notecharts |
|---|---|
| `var option = {...}; myChart.setOption(option)` | `Chart({...})`, or a template |
| `true`, `false`, `null` | `True`, `False`, `None` |
| `formatter: function (p) {...}` | `JS("function (p) {...}")` |
| `echarts.registerMap('x', geoJson)`, then `map: 'x'` | the GeoJSON itself as `map` |
| `echarts.init(dom, 'dark')`, `registerTheme` | `theme="dark"`, `theme(...)` |
| `echarts.init(dom, null, {width, height})`, a sized div | `width=`, `height=` |
| `dataset: {source: [...]}` | a DataFrame as `source` |
| `new Date(...)`, timestamps | `datetime`, pandas timestamps |
| `myChart.resize()`, dispose and rebuild | nothing: charts resize with their cell |
| an example from the gallery | `from_js("...")` prints it as Python |

A short concept page with this table, a worked conversion of one handbook
example, and the link to the option reference would let a reader use the
whole handbook. Link it from every "[ECharts docs]" mention.

Also from the handbook: **put the troubleshooting line where it's needed**
("the page will appear blank. But don't worry") rather than only at the end,
and **open concept pages with the reader's problem**, as Chart Container does.

---

## 10. A "Why notecharts" page

Proposed 2026-12-19: a page that says what notecharts does that other ways of
drawing charts in Python don't, after ECharts' feature page and Chart.js's "Why
Chart.js".

### 10.1 Where it fits the thesis

§0 says only the landing page sells. A features page is selling by design, so
it belongs to the landing, not the docs: its own page (`/why`), linked from
the landing's nav and its closing section, outside the docs sidebar. It sells
under the landing's rule, made stricter:

- **Every claim shows its evidence:** a chart, the code, or a measured number.
  ECharts' page has no numbers, so its claims can't be checked; Chart.js
  leads with GitHub stars and downloads, which say nothing about the library.
  We have measurements in AGENTS.md's History that nobody publishes.
- **Every visual is a notecharts chart,** drawn at build like the landing's.
  The page demonstrates what it describes.
- **Each section ends in a link** to the guide that does it. The page routes
  into the docs; it doesn't replace them.
- **The banned words still apply.** Say what happens, with a number.
- **Numbers are generated, not typed.** Sizes and counts come from a build
  script (`tooling/why.py`, like `showcase.py`), so they don't rot the way
  ECharts' page still cites IE9. Timings, which depend on the machine, carry
  the machine and the date.

### 10.2 The sections

Order by what a reader deciding asks first: does it fit how I work, what
does it look like, what does it cost me, what can I get out.

| Section | What it says | Evidence and visual |
|---|---|---|
| **A DataFrame in, a chart out** | Templates take columns; `group=`, `facet=`, `stack=` | A `df.head()` table beside the chart, three calls, three charts |
| **All of ECharts, as a dict** | Any ECharts option works; templates return the same dict; `to_python()` shows it | Template call → `to_python()` → the edited chart; the count of option keys in `_option_keys.json` |
| **Interactive where you read it** | Tooltips, zoom, legend toggles, the widget's click events, in Jupyter, VS Code and Colab | One live chart with "try this" labels; the click-event cell |
| **Small notebooks** | Data is packed by column, timestamps as deltas, then deflated | A bar chart of sizes: 100k timestamps 4.6 MB as JSON → 170 KB; a 3-bar chart's notebook 26 → 16.5 KB; output per chart ~12 KB |
| **Large data on canvas** | The canvas renderer, decoded in the browser, not by Python | A live 20k-point scatter; its payload (845 KB JSON → 401 KB); a 100k-point line, *to be measured* |
| **Looks, not defaults** | Nine looks, each deciding type, colour, spacing and furniture; light and dark | The landing's look switcher, or a grid of one chart in nine looks |
| **Colour that holds up** | 185 palettes, `palette()` and `gradient()`; the default's first six stay apart under colour-vision deficiencies | Palette strips; the default palette simulated for deuteranopia with its worst ΔE (11) |
| **Fonts that arrive** | Google Fonts loaded once per page, weights preloaded so canvas text is never drawn in a fallback; exports embed only the glyphs used | A saved page 4.9 → 1.9 MB; an SVG's fonts 45 KB against 1.5 MB |
| **Exports that match the screen** | PNG, SVG, GIF, MP4, WebP, offline HTML, from the same script that drew the chart; videos frame-exact | A GIF made by `save()`; export time 0.7 s with the shared browser (machine, date) |
| **Mistakes caught early** | Editor completion and hover docs for every option; typo warnings | A screenshot of a completion popup; the warning text for `itemstyle`; cost 0.2 ms per chart |
| **Code both ways** | `to_python()`, `to_js()`, `from_js()` | A JS gallery example → `from_js` → the chart |

Eleven is as many as ECharts' page; cut to the first eight if it runs long.
Lead each section with the reader's benefit in one line, then the mechanism
in one or two sentences, then the evidence. That is the order ECharts' page
gets right (mechanism named) and the evidence it leaves out.

### 10.3 Measured before publishing

- The large-data claims need a measurement on the site itself: draw time for
  20k, 100k and 1M points on canvas, in a named browser on a named machine.
  No number, no claim.
- Re-run the export and font numbers, since they were measured during
  development, not on a release.
- The size chart compares against plain JSON, which is what a notebook would
  hold otherwise; say so on the chart.

---

## 11. The site tree

Decided 2026-12-19. This replaces the sidebar sketched under "A job-first
sidebar", which had about thirty pages, several of them overlapping
("Compare categories" and "Compare groups" both taught `group=`). This tree
has 22 docs pages in four groups, read in the order a reader works: learn the
tool, draw, refine, use. Every group and page is named for a job, and every
fact has one home.

A first draft had seven groups. It was cut to four because:

- **"Go beyond templates" named a mechanism.** Its pages belonged to three
  jobs: changing a chart is refining, starting from an ECharts example is the
  alternative to a template, and reacting to clicks is using the chart.
- **Two groups held one page each** (Understand, Help), and an Introduction
  routed to pages the sidebar already lists while repeating the landing and
  `/why`. Install became the docs home; How a chart is built moved into Get
  started, right after the Quickstart shows `to_python()`.
- **Getting data in shape is the first step of drawing,** not of getting
  started.
- **"Compare categories" and "Compare groups" read alike.** The second splits
  any chart by a column, so it became "Break a chart down by group".
- **Choose a chart and the Gallery overlapped,** both thumbnails by form. Now
  Choose a chart picks a template by question, and the Gallery holds charts
  written as options dicts, beyond what templates draw.

### 11.1 The rule that prevents duplication

**Every fact has one home page.** Any other page says it in one clause, for
its own task, and links home. The table in 11.4 names each home. A fact
said again in full is a bug, like code and docs disagreeing.

Three surfaces, each with one job:

- **Site pages outside the docs sell:** the landing (`/`) and Why notecharts
  (`/why`). They show, they don't teach; every chart has its code.
- **Docs pages teach:** guides walk through a job, the one concept page
  explains, Troubleshooting fixes.
- **The reference states:** every parameter, generated from the docstrings.
  Guides never list parameters; they link to them.

### 11.2 The tree

```
/                       Landing                         sells; §5
/why                    Why notecharts                  sells with evidence; §10
/gallery                Gallery                         charts written as options dicts
/playground             Playground                      a full-page editor

/docs
  Get started
    Install                         /docs                         the docs home
    Quickstart                      /docs/quickstart
    How a chart is built            /docs/how-a-chart-is-built
  Draw your data
    Get your data in shape          /docs/data
    Choose a chart                  /docs/choose-a-chart          a template, by question
    Start from an ECharts example   /docs/echarts-examples        JS -> Python, from_js, JS()
    Compare categories              /docs/compare-categories      bar
    Show change over time           /docs/change-over-time        line
    Show how values are spread      /docs/distributions           histogram, boxplot
    Show how two measures relate    /docs/relationships           scatter
    Show parts of a whole           /docs/parts-of-a-whole        pie, stacked bars
    Show a grid of values           /docs/grids                   heatmap
    Break a chart down by group     /docs/groups                  group=, stack=, facet=
  Refine it
    Change the look                 /docs/looks                   looks, theme(), set_defaults
    Choose colours                  /docs/colours                 palette(), gradient()
    Add titles, labels and notes    /docs/labels                  title, axis names, labels, marks
    Change any part of a chart      /docs/options                 options=, chart.options, with_options
  Use it
    Save as an image                /docs/images                  PNG, SVG, JPEG, size, browser
    Make a GIF or video             /docs/videos
    Put it in a web page            /docs/web-pages               to_html, offline pages
    React to clicks                 /docs/clicks                  widget()
  Troubleshooting                   /docs/troubleshooting         ungrouped, last

/docs/reference         generated from the docstrings, grouped as today
/docs/options-reference generated from ECharts' option.json (§6.1), later
```

Draw your data has ten pages. If that reads long, Show a grid of values is
the first to drop: heatmaps would then live in Choose a chart and the
reference.

**Left out on purpose:**
- **A guide per template.** Eight template pages would repeat the
  reference. Guides are named by the reader's question; radar is in Choose a
  chart and the reference only, until readers ask for more.
- **A concept page per subsystem.** Looks, data and exports are explained
  inside their guides, where the reader is when they need it. One concept page
  holds what every guide relies on: what a chart is.
- **An Introduction page.** The landing and `/why` introduce; the sidebar
  routes. The docs home is Install, ending in the three ways in.
- **"Where you work" as its own page.** Jupyter, VS Code, Colab and offline
  are four lines in Install.
- **"Size it for slides" as its own page.** Size matters when saving, so it
  lives in Save as an image; `set_defaults` sizes every chart, in Change the
  look.
- **Maps and animation guides.** Both are real features, but the cast has no
  GeoJSON and no timeline data yet. Add "Put values on a map" and "Animate a
  chart" to Draw your data when they do. `df.plot` gets a section in Get your
  data in shape, not a page.
- **"Coming from plotly, matplotlib or Altair".** Worth writing once the
  guides exist, since it is a list of links into them.

### 11.3 What each page holds

Datasets are the cast: weather (`seattle-weather.csv`), electricity
(`iowa-electricity.csv`), penguins (`penguins.json`), temperatures
(`global-temp.csv`).

**Get started**

| Page | Holds | Data |
|---|---|---|
| Install (docs home) | pip, uv, conda; extras (widget, video); where charts show (Jupyter, VS Code, Colab, `display()` elsewhere); online by default, `NOTECHARTS_OFFLINE=1` for offline; one line that exports need a browser, linking to Save as an image. It ends in three ways in: the Quickstart, Choose a chart, Start from an ECharts example. No feature list: that is `/why`. | none |
| Quickstart | As built: one chart from `read_csv` to PNG in seven steps. Add: what to try on the chart (hover, zoom, legend), and a recap before "Check your result". | weather |
| How a chart is built | A chart is its options plus settings (look, size, renderer, pixel ratio), and the difference between the two. The options' skeleton (`title`, `legend`, `xAxis`, `yAxis`, `series`, `dataset`) as a labelled diagram. What a template writes. Who wins: `options=` over the template, the template over the look. What happens at each draw: copy to plain values, fit the bands, compress, decode, render. One rendering path for notebook, widget and exports. Why options stay ECharts' own. | weather |

**Draw your data.** Each guide has the shape in AGENTS.md: the finished
chart, the choice when there is one, the data as a table, steps, Check your
chart, optional steps, next.

| Page | The job, in steps | Choice table | Data |
|---|---|---|---|
| Get your data in shape | How templates read data: column names, a list or dict of columns, the index as default x. Long against wide, with `melt`. Templates never aggregate: `groupby` first. pandas, polars, numpy, plain lists. Missing values. Dates. Many rows. `df.plot` as pandas' backend. Every guide's "Before you start" links here instead of repeating any of it. | long or wide | electricity, weather |
| Choose a chart | Your question → the template → its guide, as a grid of thumbnails, one per question. Radar and the forms without a guide link straight to the reference. For a chart no template draws, it points to Start from an ECharts example and the Gallery. | the grid is the page | all |
| Start from an ECharts example | The table from §9.1 (`true` → `True`, `function` → `JS()`, `registerMap` → the GeoJSON, `init(dom, 'dark')` → `theme=`, ...). Paste an example into `from_js()`; swap its data for a DataFrame; edit the result. Python values ECharts can't hold (DataFrames, arrays, dates, GeoJSON) go straight in. Every "ECharts docs" link on the site can point here first. | template or example | an ECharts gallery example, then weather |
| Compare categories | Total generation by source in one year: draw bars, sort them, turn them horizontal for long names, label each bar. | vertical or horizontal | electricity |
| Show change over time | Daily highs, then a monthly average, then highs and lows together; date axes, gaps, a long series with a zoom bar. It starts where the Quickstart stops and links to it rather than repeating it. | line, area or step | weather, temperatures |
| Show how values are spread | Daily highs: a histogram, then bins, then one box per month. | histogram or boxplot | weather |
| Show how two measures relate | Flipper length against body mass: dots, coloured by species, sized by a third column. | colour or size for the third column | penguins |
| Show parts of a whole | Each source's share of generation: a pie, then why stacked bars over years show the change a pie can't. | pie or stacked bars | electricity |
| Show a grid of values | Average high by month and year: a heatmap, its colour scale, its labels. | none | weather |
| Break a chart down by group | The home of `group=`, `stack=` and `facet=`: the sketch under "A guide, sketched". Every other guide links here for groups. | side by side, stacked or panels | electricity |

**Refine it**

| Page | Holds | Data |
|---|---|---|
| Change the look | The nine looks, shown as one chart in each, light and dark, described by what you see. Pick one per chart (`theme=`) or for all (`set_defaults`, which also sets every chart's size). Adjust one with `theme()`: font, colours, overrides. | weather |
| Choose colours | Palettes by kind (categorical, sequential, diverging), `palette=` on a template, `palette()` and `gradient()` for any colour option, `browse_palettes()`. Colour-vision safety of the default. | electricity |
| Add titles, labels and notes | Title and subtitle, axis names and units, data labels, a formatter with `JS()`, reference lines and bands (`markLine`, `markArea`), the tooltip. All through `options=`, so it links to Change any part of a chart for the mechanism. | temperatures |
| Change any part of a chart | The job: print a template's options with `to_python()`, find the key in the ECharts docs, change it. The choice table: `options=` on the template (usual), `chart.options[...]` in place, `with_options()` for a copy, `Chart({...})` from scratch. Check: an unknown key draws nothing, a near miss warns. | weather |

**Use it**

| Page | Holds | Data |
|---|---|---|
| Save as an image | `save("x.png")` and `to_image()`; PNG, JPEG or SVG and when to use which; size and `pixel_ratio` for slides, reports and print; fonts embedded in SVG; the browser: found by itself, `install_browser()` where there is none, Linux libraries. | weather |
| Make a GIF or video | GIF, MP4, WebP; what is recorded (the entry animation, a timeline); `fps`, `duration` for endless motion; ffmpeg and the `video` extra. | temperatures |
| Put it in a web page | `to_html()` for a fragment, `page=True` or `save("x.html")` for a page that works offline; size in a page; a strict CSP; when to use `to_js()` instead. | weather |
| React to clicks | `chart.widget()`, `on_click`, redrawing from Python; the `widget` extra. | penguins |

**Troubleshooting**

Symptoms that cross guides, each with its cause and fix: nothing shows; a
blank box offline; fonts look wrong; no browser found; Linux libraries
missing; a key does nothing; a near-miss warning; a zigzag line from repeated
x values; a chart too slow to draw. A guide's own "Check your chart" stays in
the guide and links here only for these.

### 11.4 Where each fact lives

| Fact | Home | Others say one clause and link |
|---|---|---|
| Install commands, extras | Install | Quickstart's "Before you start" |
| Offline (`NOTECHARTS_OFFLINE`) | Install | Troubleshooting, Put it in a web page |
| Exports need a browser, `install_browser()` | Save as an image | Install, GIF or video, Troubleshooting |
| Column references, long and wide, never aggregates | Get your data in shape | every Draw guide's "Before you start" |
| `group=`, `stack=`, `facet=` | Break a chart down by group | Parts of a whole (stacked bars), Choose a chart |
| `options=`, `chart.options`, `with_options` | Change any part of a chart | Quickstart step 6, Add titles, the templates' reference |
| Who wins (options, template, look) | How a chart is built | Change any part, Change the look |
| JS → Python, `from_js`, `JS()` | Start from an ECharts example | Add titles (formatter), reference `JS` |
| Looks, `theme()`, `set_defaults` | Change the look | Quickstart step 5, landing |
| Palettes, `palette()`, `gradient()` | Choose colours | Change the look |
| Size, `pixel_ratio` | Save as an image | Change the look (`set_defaults`), web pages |
| The drawing pipeline, compression | How a chart is built | `/why` (with numbers) |
| Which template for which question | Choose a chart | the landing, Install's ways in |
| What every parameter means | the reference | guides, in one clause for their task |

### 11.5 From the current pages

| Today | Becomes |
|---|---|
| Introduction | removed; its routes go to Install, "What comes with it" to `/why` |
| Installation | Install, the docs home; "Exports need a browser" shrinks to a line |
| Quickstart | Quickstart, plus "try this" and a recap |
| How notecharts works | How a chart is built |
| Templates | Choose a chart, Get your data in shape and Break a chart down by group |
| ECharts options | Change any part of a chart and Start from an ECharts example |
| Data | Get your data in shape |
| Looks | Change the look |
| Colour | Choose colours |
| Exporting | Save as an image, Make a GIF or video, Put it in a web page |

Old URLs redirect to their new homes. Nine pages are written new: the six
chart-form guides (Compare categories to Show a grid of values), Add titles,
labels and notes, React to clicks and Troubleshooting.

### 11.6 Order of writing

1. **The skeleton:** the sidebar, renames, redirects and the pages that only
   move (Install, Change the look, Choose colours, How a chart is built).
2. **The hubs everything links to:** Get your data in shape, Break a chart
   down by group, Change any part of a chart. Written first, the other guides
   can link instead of explaining.
3. **The Draw guides,** one per commit, each with its finished chart.
4. **Use it** (three guides from Exporting, then React to clicks), then Start
   from an ECharts example and Add titles.
5. **Choose a chart and Troubleshooting last,** since both route to pages
   that must exist.

---

## 12. Design guidelines

Written 2026-12-19. The site should look like its content: charts and code on
a calm page, with nothing competing for attention. Every rule below removes
something; when in doubt, leave it out.

### 12.1 Type

- **Four sizes, plus one for the landing headline:**

  | Name | Size | For |
  |---|---|---|
  | small | 14 px | UI chrome, captions, table cells, code |
  | body | 16 px | prose, lists, card text |
  | large | 20 px | the lead paragraph under a title, h3 |
  | heading | 24 px | h2, page titles in cards |
  | display | 48 px (36 on phones) | the landing's h1 only |

  A docs page's own title uses Fumadocs' h1. Nothing else gets a size of its
  own: `components.css` today has nine (0.7 to 0.92 rem), each a few pixels
  off the next, which reads as noise, not hierarchy.
- **Nothing under 14 px.** Not captions, not keyboard hints, not tab labels,
  not footnotes. If a thing doesn't earn 14 px, remove it. Text that needs
  shrinking to fit is too long.
- **Two weights:** 400 for text, 600 for headings and the one primary button.
  Fumadocs' own 500 in the sidebar stays. Hierarchy comes from size and space,
  not from bold.
- **No eyebrows.** No small line above a heading ("Python · Apache ECharts 6
  · ...", "Features", "Step 1"), no kickers, no all-caps labels, no
  letter-spaced small text. A heading says what the section is; what an
  eyebrow would say goes in the sentence under it or nowhere.
- **Sentence case** for every heading, button, tab and link. No title case,
  no capitals for emphasis.
- **Tight tracking only at display sizes** (the landing h1 and h2s); body text
  keeps the font's own spacing.
- **Measure and leading:** prose at 60 to 75 characters a line; line height
  1.6 for body, 1.2 for headings.
- **Monospace only for code and literal values,** never for labels, numbers
  in prose or decoration.
- **No italics for emphasis.** If a word needs stress, rewrite the sentence.

### 12.2 Colour

- **Two text colours:** ink for text, ink 2 for secondary text. Grey 400
  (`--nc-ink-3`) is for rules, gutters and code comments, never for text a
  reader must read: it is 2.3:1 on the light page (4.1:1 on dark).
- **All text at 4.5:1 or more** against its surface, in light and dark.
- **Orange once per view:** the primary button or the focus ring, never both
  competing, and never as text on a light surface (§ Brand).
- **Colour lives in the charts.** The page around them is sleet, paper and
  ink. No tinted section backgrounds, gradients, glows, coloured borders or
  highlight boxes. The sunset ramp appears only in the wordmark.
- **Callouts are rare and plain:** a thin rule and a one-word label in body
  weight, no coloured fills or icons. A page with more than two has too many.

### 12.3 Space and surfaces

- **A short spacing scale on a 4 px grid:** 4, 8, 16, 24, 48, 80. Space inside
  a component is 8 or 16; between paragraphs 16; between sections 48; between
  landing sections 80.
- **Separate with space first, then a line, and only then a box.** Boxes are
  for what a reader acts on or reads as a unit: code, charts, the install box,
  cards that link.
- **One radius (8 px), one border (1 px, `--nc-rule`), no shadows.**
  Popovers and the search dialog keep Fumadocs' shadow, since they float.
- **No box inside a box.** A card holds text or a chart, never another card.
- **One content width** per page kind: prose at its measure, examples and
  tables allowed to run to the page's full width.

### 12.4 Components

- **Two button kinds:** filled (primary) and outlined. One primary per view.
- **Icons only where they do something:** copy, search, theme, external link,
  menu. No icons beside headings, in cards or in lists for decoration.
- **No badges, pills or chips** except the version badge ("New in 0.4"), in
  one style, and the look buttons, which are controls.
- **No emoji, no illustrations, no stock imagery.** The only pictures are
  charts notecharts drew and, where unavoidable, screenshots of an editor.
- **Labels are verbs or destinations:** "Copy", "Run", "Open in playground",
  "Save as an image". Never "Learn more", "Click here", "Read more" or "→"
  alone.
- **Tables for comparisons, lists for sequences, prose for reasons.** No
  feature grids of icon, title and blurb.

### 12.5 Charts on the page

- **Charts are the visual.** Nothing decorates around them.
- **Every chart has its code beside or above it,** and the code runs as shown.
- **One height per context:** guide examples, gallery cards and the landing
  hero each have one height, so a column of charts lines up.
- **Thumbnails are drawn for their size,** with axis labels hidden rather
  than shrunk below 14 px on screen.
- **Never a blank box:** a poster or a reserved space until the chart draws
  (§3.6).

### 12.6 Motion

- **No entrance animations,** parallax, scroll-triggered reveals or animated
  counters.
- **Hover and focus changes only,** at 150 ms or less.
- **The charts' own animation is the only motion,** and it respects
  `prefers-reduced-motion`.

### 12.7 Both modes, every size

- **Light and dark are equals:** each page is checked in both before it ships,
  as looks are (§6 of AGENTS.md).
- **Phones get the same content,** one column, nothing hidden. Tap targets at
  least 40 px tall.
- **A visible focus ring** (orange) on everything that takes focus.

### 12.8 What breaks these today

| Where | What | Fix |
|---|---|---|
| Landing hero | An eyebrow: "Python · Apache ECharts 6 · Jupyter, VS Code, Colab" | Remove; where it runs is said in "Where it runs" |
| Landing | `text-xs` (12 px) on the install tabs, the skill note, the look buttons and the licence line | 14 px, or remove the skill note |
| `components.css` | Nine font sizes from 0.7 to 0.92 rem; the playground's `kbd` at 0.7 rem (11 px) | Map each to small (14) or body (16); drop the `kbd` hint or show it at 14 |
| Landing and components | Weights 500 and 600 mixed for the same roles | 400 and 600 |

### 12.9 Keeping them

- **Sizes, colours, radius and spacing are tokens** in `tokens.css`; nothing
  else writes a raw value. Components use the tokens or Tailwind's matching
  steps (`text-sm`, `text-base`, `text-xl`, `text-2xl`).
- **A test in `tests/test_site.py`** fails on `text-xs`, any `font-size`
  under 0.875 rem, `uppercase`, `tracking-wide*` and `font-bold` in `src/`,
  `components/` and `styles/`.
- **A new component is done** when it uses only the scale above and has been
  looked at in light and dark, on a phone and on a wide screen.
