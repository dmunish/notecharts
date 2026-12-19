# Rewriting the docs site

The plan for a ground-up rewrite of the docs site, and the study behind it.
Written 2026-12-19. It replaces the review written on 2026-12-18 and 19
(`REVIEW.md`, renamed to this file).

- **§1–§4: the study.** What the best docs sites agree on, where all of them
  fall short, and where we stand.
- **§5–§14: what each part of the site should be.** Decisions from the
  earlier review are kept where this study confirmed them and changed where
  it didn't: the page kinds, the site tree, the design rules, the Why page
  and how much of ECharts to host.
- **§15–§18: the rewrite.** What makes it exemplary, the examples and
  showcase, the playground, and the order of work.

The rewrite keeps three things from today's site: Fumadocs' default look
with few changes, small customisations like the scrollbars, and how the
playground works.

**Sites studied:**

- **The ones we want to be like:** Supabase (`supabase.com/docs`), Stripe
  (`docs.stripe.com`) and Sentry (`docs.sentry.io`).
- **Our close alternatives:** Altair, Bokeh, Plotly and Chart.js, plus
  ECharts' home, feature page and handbook.

I read each site for seven things:

- its home page;
- how it splits content into a hierarchy;
- its site tree;
- the words it uses;
- where it sells and where it explains;
- how reference and task pages divide;
- its visuals and how a reader moves through it.

I read the text of about ten pages per site and the layout in a browser.
There are three gaps. Bokeh could only be read in the browser, because fetching
it failed on DNS. Stripe's sidebar and Supabase's right rail come from
screenshots. ECharts' option reference and example gallery are drawn by
JavaScript, so they are known from an earlier visit.

**The rule used throughout:**

- **When all of them do something, we take it,** unless we can name the reason
  it doesn't apply to us. Eight teams don't land on the same choice by
  accident.
- **When all of them fail at something, we put the effort there.** That is how
  to be exceptional without being different.

**Contents:**

1. The short version
2. What they agree on, question by question
3. Where all of them fall short
4. Where we stand
5. The two front doors: landing and docs home
6. The site tree
7. Page shapes
8. Wording
9. The reference
10. Troubleshooting
11. The page shell and the reader's path
12. Design guidelines
13. A "Why notecharts" page
14. How much of ECharts to host
15. The rewrite: what makes it exemplary
16. Examples and showcase
17. The playground
18. Order of work

Appendix: notes per site.

---

## 1. The short version

1. **Two front doors, each with one job.** Every product studied has a
   marketing home and a docs home: supabase.com and its docs, stripe.com,
   sentry.io, chartjs.org and ECharts' home and handbook. The marketing page
   sells by showing. The docs home routes, and the three we want to be like
   open it with one action to copy, above any link.
2. **The reference is its own place.** All eight sites keep it at the top
   level, generated and uniform. Guides link into it at the parameter, and
   reference entries link back to a guide.
3. **Learning, recipes and lookup are separate.** The order is always a start
   page, guides by topic, then the reference. All five charting sites add a
   gallery as a fourth top-level place.
4. **Names are the reader's words.** Use a job where the reader has a job
   (Stripe: "Accept online payments"). Use a chart's name where the reader
   thinks in charts. All five charting sites name their chart pages by form
   ("Bar charts"), because that is what people search for. **This changes the
   tree from the earlier review** (§6).
5. **Every page opens the same way:** a title, one sentence saying the
   outcome, then the content. Seven of the eight do it (not ECharts).
6. **Steps are numbered and imperative, and end in something the reader can
   see:**
   - Sentry's "Verify" step sends a real error and says where it shows;
   - Stripe has "You should now have…";
   - Bokeh ends with a recap.
7. **The core noun is defined once.** Plotly defines its figure and Chart.js
   shows its config as a skeleton. Altair and ECharts never define theirs, and
   that is the weakest part of both onboardings.
8. **Sell with structure and facts, not adjectives.**
   - Stripe pins "Most popular" and scores an integration "Complexity 2/5".
   - Chart.js states the cost of its canvas renderer.
   - Every claim that went stale is an adjective or a typed number: Chart.js
     still says "IE11+", ECharts still cites IE9.
9. **One shell everywhere:**
   - top tabs, a sidebar, "On this page", breadcrumbs and ⌘K search;
   - Ask AI, copy as Markdown and the last-updated date;
   - previous and next links, and light and dark mode.

   None of this is distinctive any more, and readers expect it.
10. **Be best where all of them are weak:**
    - troubleshooting;
    - page length;
    - one name per thing;
    - claims that go stale;
    - showing the data;
    - a chart beside the code that made it.

---

## 2. What they agree on, question by question

### 2.1 The home page

| Site | The docs home opens with | Then routes by | What sells |
|---|---|---|---|
| Supabase | An "Agent prompt" box with a CLI tab | Framework (24 cards), product (5), database add-ons (5), client library (6), migration (12), more (8) | One line on 13 of the ~64 cards |
| Stripe | "Get started with Stripe" (button) | 9 jobs in 3 groups ("Accept payments online", "Sell subscriptions", "Set up your development environment"), then 27 products | Nothing beyond the subtitle |
| Sentry | "Set up with Sentry CLI" (a box with a cURL / PowerShell / Homebrew / npx menu), then "or" "Set up manually" | 22 platforms as a grid, integrations, agent integrations | One subtitle; seven capability bullets in its Markdown version |
| Bokeh | One paragraph | Experience: "If you are new to Bokeh", "If you have some basic knowledge", "If you need more advanced information" | One sentence |
| Chart.js | "Welcome to Chart.js!" and five routes, the first marked "best if you're new" | Experience | "Why Chart.js" below, which admits trade-offs |
| Altair | 24 chart thumbnails, above the title | Four cards: Getting Started, User Guide, Examples, API | One pitch paragraph |
| Plotly | A one-line intro | 62 thumbnail cards in 14 chart families | The Dash upsell, on every page |
| ECharts | Its handbook opens on Get Started itself | n/a | n/a |

**What they agree on:**

- **The docs home is not the marketing page.** Every product keeps both. The
  docs home assumes the reader has already chosen the product.
- **An action comes first.** All three we want to be like put a copy box or
  a button above any link. No docs home opens with a paragraph about the
  product.
- **Routes follow the reader,** never the library's modules. They go by where
  the reader works (Supabase, Sentry), by what they want (Stripe) or by how
  much they know (Bokeh, Chart.js).
- **Charting libraries add pictures.** Altair and Plotly open on thumbnails,
  because a charting reader's first question is "can it draw this?".

**Where they slip:**

- **A router grows into a sitemap.** Sentry's home has about 230 links and
  Supabase's about 64 cards.
- **The install line goes missing.** Altair's home, chartjs.org and Plotly's
  home have no install command at all.

### 2.2 The hierarchy

| Site | Top level | Depth | The reference |
|---|---|---|---|
| Supabase | Tabs: Start, Products, Develop and deploy, Run and manage, Self-hosting, Reference, Resources | up to 4 | Own tab, per language; ~150 entries for Python |
| Stripe | Tabs: Get started, Payments, Revenue, Risk, Data, Money management, More; "APIs & SDKs"; Help | 3–4 | `/api`, its own layout |
| Sentry | Tabs: Get Started, SDKs, Product, AI, Concepts, API | 3–4 | An options page per platform; the API |
| Altair | Getting Started, User Guide, Examples, API | 2 | API |
| Bokeh | First steps, User guide, Gallery, Reference (and Contribute, Releases, Tutorial, Community) | 2–3 | Reference |
| Plotly | Quick Reference and Examples, with Fundamentals filed inside Examples | 2 | Figure reference and API reference |
| Chart.js | Getting Started, General, Configuration, Chart Types, Axes, Developers, Migration; Samples; API | 2 | API (TypeDoc), plus option tables on each page |
| ECharts | Handbook (Get Started, Basics, Concepts, How To Guides, Best Practices), Option, API, Examples | up to 4 | Option and API |

**What they agree on:**

- **The reference is separate and at the top level,** on all eight sites.
  Learning and looking up are different modes, and readers switch between
  them on purpose.
- **There is one learning path:** start, then guides by topic, then the
  reference.
  - Bokeh's is the clearest: First steps, User guide, Gallery, Reference.
  - Plotly writes the split down: "use our documentation in three main ways".
- **Charting sites give the gallery its own top-level place:** Altair's
  Examples, Bokeh's Gallery, Plotly's card grid, Chart.js's Samples and
  ECharts' Examples. That is five of five.
- **Libraries stay shallow.** Altair, Bokeh, Chart.js and Plotly go two levels
  deep. Only product suites (Supabase, Stripe, Sentry) need four.
- **Concepts are few and named as such:** Sentry has a Concepts tab, ECharts 8
  concept pages, Plotly 5 Fundamentals, and Bokeh an Introduction section.

**Where they slip:**

- **Concepts get filed among recipes.** Plotly puts its Fundamentals under
  "Examples".
- **The reference becomes a flat wall.** Altair's API is hundreds of schema
  classes in one alphabetical list.

### 2.3 The tree and its names

| Site | Groups | Entries |
|---|---|---|
| Stripe | Products as tabs | Hubs: jobs ("Accept online payments", "Collect payments with invoices"). Objects: nouns ("Payment Intents") |
| Supabase | Products | Guides: nouns ("Full Text Search"). Reference: tasks ("Fetch data", "Column is equal to a value"). Quickstarts: "Use Supabase with Next.js" |
| Sentry | Product groups as verbs (Detect, Debug, Measure, Automate) | Features as nouns (Logs, Tracing); titles "[Thing] for Python" |
| Plotly | Chart families (Basic, Statistical, Scientific, Financial, Maps…) | "Bar Charts", "Box Plots", "Histograms" |
| Bokeh | User guide topics (Basic plotting, Appearance, Interaction, Output options) | "Bar charts", "Scatter plots", "Lines and curves" |
| Chart.js | Areas (General, Configuration, Chart Types) | "Bar Chart", "Legend", "Animations" |
| ECharts | Concepts, How To Guides | "Basic Bar", "Stacked Bar", "Dataset" |
| Altair | User Guide, gallery families | "Encodings", "Marks"; gallery "Simple Bar Chart" |

**What they agree on:**

- **Each entry is named with the word the reader would search for.** For
  payments that word is a job, for monitoring a feature, and for charts the
  chart's name. All five charting sites name chart pages by form. Nobody
  searches "show change over time python"; people search "line chart python".
- **Groups are areas or jobs; entries are the reader's word.** Sentry's verb
  groups over noun entries are the cleanest version of this.
- **Internal module names never appear in the sidebar.** No site has an
  "Exporting module" or a "Templates" section. Bokeh is the one exception,
  and it names its interface only in a card blurb.

**Where they slip:** one thing gets two names, everywhere.

- Plotly says "AI and ML" in the sidebar and "Artificial Intelligence and
  Machine Learning" on its home.
- Altair says "Examples", "Example Gallery" and "Gallery".
- ECharts calls one page "Chart Configuration" in the nav and "Option" in
  links, and gives another the sidebar label "Canvas vs. SVG" over the title
  "Render with SVG or Canvas".
- Sentry's labels differ from its URLs ("Capturing Errors" lives at
  `/usage`).

### 2.4 Wording

**What they agree on:**

- **A title and one sentence of outcome, on every page:**
  - Stripe: "Securely accept payments online."
  - Supabase: "How to use full text search in Postgres."
  - Sentry: "Learn how to set up Sentry in your Python app, capture your
    first events…"
  - Plotly: "How to make Bar Charts in Python with Plotly."
- **Numbered imperative steps** in every quickstart: Supabase "1. Create a
  Supabase project", Stripe "Create a Checkout Session", Sentry "Initialize
  the Sentry SDK" and "Verify Your Setup". Bokeh numbers its first steps.
- **Guides say "you"; the reference doesn't.** Stripe's reference reads
  "Creates a PaymentIntent object."
- **Each argument comes with its purpose,** and the unit where there is one.
  Bokeh: "`line_width`: define the line width (in pixels, optional)".
- **Limits and gotchas sit where they bite:**
  - Supabase opens its passwords guide by separating the database password
    from a user's password.
  - Chart.js: "Borders are filled, not stroked."
  - ECharts lists which series can't use `dataset`.
  - Altair admits its default types "are by no means always the correct
    choice!"
- **The short form is shown beside the explicit one:**
  - Bokeh's `x_range=fruits` is "a convenient shorthand" for a FactorRange.
  - Altair has method and attribute syntax tabs.
  - Plotly writes one change five ways.
- **Version marks:** Plotly writes "New in v5.5", Sentry puts a NEW badge in
  the sidebar, and Altair has "new" pills in its gallery.
- **The core noun is defined, with a note on terms:**
  - Plotly: figures are "trees with named nodes called attributes".
  - Its templates page opens with a "Note on terminology".
  - Chart.js shows `{type, data, options, plugins}` as a skeleton and gives
    each key one sentence.

**Where they slip:**

- **Filler openings:** Sentry's cards say "Learn more about…", and Chart.js
  opens with "Let's get started with Chart.js!".
- **A "we" stance:** Plotly and ECharts write "we can see", "we recommend".
- **Typos:** ECharts writes "EChart v4.0", "You are welcomed to cite", "Expect
  from" (for except).
- **Two names for one thing:** see 2.3.

### 2.5 Selling and explaining

**What they agree on:**

- **The docs we want to be like hardly sell.** What selling there is comes
  through structure.
  - Stripe's hub puts "Most popular" first.
  - A Stripe guide opens with a card per option: "Integration effort:
    Complexity 2/5", the integration type, and how far it can be customised.
  - "How Checkout works" has a table of what is built in and what you can
    customise.
- **Pitches are one factual line where they exist:** Sentry's seven
  capability bullets, Supabase's card blurbs ("Globally distributed,
  server-side functions").
- **Honesty about costs is the persuasive part.** Chart.js's "Why Chart.js"
  says plainly that a canvas renderer can't be styled with CSS.
- **Every sales line that hurts a site is an adjective, an upsell or a stale
  fact:**
  - Plotly's Dash block, on every page and sometimes twice;
  - Altair's "simple, friendly and consistent API … empowers you";
  - ECharts' feature page, written in adjectives with no measurements, still
    discussing IE9 and ECharts 4;
  - Chart.js's home claiming "IE11+" while its docs say IE11 support was
    dropped in version 3.

**Where they slip:** agent banners. Stripe's "Start here: Integrate with
Stripe using skills and plugins" and Sentry's "For AI Agents" block sit above
the content on every page. They push the page down for every human reader.

### 2.6 Reference and task pages

**What they agree on:**

- **The two are always separate, and linked both ways:**
  - **Guide to reference, at the parameter:** Stripe links `line_items` to its
    reference anchor, Sentry's init snippet links every option, and ECharts'
    Basic Bar links `option#series-bar.barWidth`.
  - **Recipe to guide or reference:** Altair's gallery has "Learn more in
    these related doc sections", every Plotly chart page ends in a Reference
    section, and Sentry pages end in "Next Steps".
- **Reference entries are uniform:**
  - Sentry gives each of its ~69 options a Type, Default and ENV Variable
    table.
  - Chart.js uses columns Name, Type, Scriptable, Indexable, Default.
  - Supabase gives every method Parameters and named Examples (11 on
    `select`).
- **The quickstart is not a guide.** Stripe's quickstart is one runnable
  program, and its "Accept a payment" guide explains. Supabase writes a
  quickstart per framework.
- **Chart pages climb a ladder:**
  - ECharts' Basic Bar goes simple, multi-series, customised;
  - Bokeh's Bars goes Basic, Sorting, Filling, Stacking;
  - Chart.js's step-by-step guide grows one chart, with a screenshot per
    step.
- **The result sits beside the input:**
  - Supabase puts a Data table after each search example;
  - Sentry lists where each captured event appears;
  - Chart.js shows a screenshot after each step.

**Where they slip:**

- **Samples that can't be copied:** Chart.js's samples hide their
  boilerplate, and its tutorial needs a vendor's demo token.
- **Toy data:** Bokeh's examples run on fruits and `[6, 7, 2, 4, 5]`.

### 2.7 Visuals and the reader's path

| | Supabase | Stripe | Sentry | Altair | Bokeh | Plotly | Chart.js |
|---|---|---|---|---|---|---|---|
| Top tabs | ✓ | ✓ | ✓ | ✓ | ✓ | – | ✓ |
| ⌘K search | ✓ | ✓ | ✓ | ✓ | ✓ | ? | ? |
| Ask AI | ✓ | ✓ | ✓ | – | – | – | – |
| Copy or view as Markdown | ✓ | ✓ | ✓ | – | – | – | – |
| Last updated | ✓ | – | ✓ | – | – | – | ✓ |
| Breadcrumbs | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| On this page | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Previous / next | ? | – | – | ✓ | ✓ | – | ✓ |
| Version marks | – | – | ✓ | ✓ | – | ✓ | ✓ |
| Edit on GitHub | – | – | – | – | – | ✓ | – |

ECharts' handbook has "Edit this page on GitHub" with contributor avatars. A
"?" is something the text didn't show and the browser wasn't checked for.

**What they agree on:**

- **Every page carries agent tools** on all three sites we want to be like:
  `.md` pages, `llms.txt`, copy as Markdown, Ask AI. ECharts serves an
  `llms.txt` too.
- **A routing note at the top catches the reader on the wrong page:**
  - Sentry: "Using a framework? This guide focuses on plain Python."
  - Stripe: "Not a developer?"
- **A choice is tabs on one page, not separate pages.** Stripe opens "Accept
  a payment" on Checkout · Elements · Mobile tabs, and Supabase switches
  language in place. Where Stripe splits variants into separate pages
  instead, they repeat each other, and its quickstart ends up titled "Full
  hosted page".
- **Install is one box with a menu of variants,** like Sentry's cURL /
  PowerShell / Homebrew / npx.
- **The reader's context persists:** Sentry's platform switcher sits at the
  top of the sidebar, and Supabase and Stripe remember the language.
- **The page is calm:**
  - one accent colour;
  - body text at 16 px or more;
  - code blocks with file names;
  - colour kept for the product's own output and the one button.

  Stripe is light by default, Sentry and Supabase dark.

---

## 3. Where all of them fall short

These are the places to put the effort. Each comes with what we do instead.

| Weakness | Seen | Ours |
|---|---|---|
| **Troubleshooting** | Supabase: a flat, off-site list of hundreds of links. Sentry: a grab-bag that still covers Python 2. Altair: the page 404s. Stripe: a flat table of ~230 error codes. Plotly: no page. | A page of symptoms, each with its cause and fix, at stable anchors that notecharts' own error messages link to (§10) |
| **Page length** | Stripe's testing page is 137k characters, Plotly's export page 93k, Sentry's options 47k, Supabase's passwords guide 40k | A budget: a guide's prose stays under about 1,500 words, and a longer one splits by job (§7) |
| **Two names for one thing** | All of them (2.3) | Sidebar label = H1 = the words in the URL, one name per thing across the site, checked by a test (§8) |
| **Claims that go stale** | Chart.js "IE11+", ECharts' IE9, Plotly's two Dash domains | Numbers generated at build; the version written in one place (§13) |
| **Data never shown** | Only Supabase shows a table, and only on some pages | The data as a table before the first chart of every guide (§7) |
| **Chart away from its code, or code that can't be copied** | Chart.js's samples, Bokeh's toy data, Plotly's cells far from their output | Every chart beside the code that made it; the code runs as shown, on the dataset cast |
| **Banners above the content** | Plotly's upsell, Stripe's and Sentry's agent banners | Agent tools in the page header row, beside "Copy page"; nothing between the title and the content |

---

## 4. Where we stand

**Done since the first review:**

- The rules are in AGENTS.md §6:
  - teach, don't sell;
  - four kinds of page;
  - sentences with the reader as the subject;
  - no words about ourselves;
  - the dataset cast;
  - the design rules.
- The quickstart is one job on one dataset (977 words): from `read_csv` to a
  saved file, ending with a check.
- The landing page has:
  - a chart and its code as one object, with a look switcher that rewrites
    `theme=`;
  - install tabs (pip, uv, agent skill);
  - a gallery whose cards each show their code.
- The scrollbars are thin, and agent tools exist (`.md` pages, `llms.txt`,
  copy as Markdown, open in ChatGPT or Claude).

**Against what the sites agree on:**

| They agree on | Us |
|---|---|
| A docs home that starts with an action, then routes | "Introduction": a paragraph that sells, a toy `sales` DataFrame, then "Two ways to make a chart" |
| Reference separate and generated | ✓ (30 pages from the docstrings), but one column, with a 17-line signature and the six style keywords written out on every template |
| Learning, recipes and lookup separate, plus a gallery | Guides and reference ✓; no gallery in the docs |
| Names in the reader's words | Sidebar groups Start, Charts, Looks, Output; pages "Templates", "ECharts options", "Exporting": the library's modules |
| Title plus one outcome sentence | Descriptions exist; some describe the library ("written the way the ECharts docs write it") |
| Numbered steps ending in a visible result | Quickstart ✓; other guides are feature tours |
| The core noun defined once | "Options" and "ECharts options" are used and never defined |
| Each argument with its purpose | Partly |
| The routing note for the wrong reader | None |
| Uniform reference entries | ✓ in content (one docstring style), ✗ in layout |
| Gallery and recipe pages link back to the guide | Reference has "Guide:" lines ✓; there is no gallery yet |
| The shell: search, Ask AI, copy as Markdown, breadcrumbs, on this page, date, previous and next | ✓ mostly, from Fumadocs |
| Troubleshooting | None |

Ten guides hold 3,778 words in all.

---

## 5. The two front doors: landing and docs home

### 5.1 The landing (`/`): show, and sell by showing

It is built and stays as it is. Fix the breaches of §12 (the eyebrow and the
12 px text), then add only these:

- **Where it runs and what it saves,** as facts with real files: the hero's
  SVG, GIF and offline HTML, downloadable.
- **A link to `/why`** in the nav and in the closing section.
- **Thumbnails by chart family** link to Examples. That is Altair's and
  Plotly's front page, made one section of ours.

### 5.2 The docs home (`/docs`): an action, a check, three routes

This page is Install, as decided before. The study gives it a shape:
Sentry's "Set up with Sentry CLI", then "or" "Set up manually". It holds
twelve links at most, because a router that grows becomes a sitemap.

```
Install notecharts
Install it, check that a chart shows, then pick where to start.

┌ pip │ uv │ conda │ Agent prompt ────────────────────────────────┐
│ pip install notecharts                                    [copy] │
└──────────────────────────────────────────────────────────────────┘
  Extras: notecharts[widget] for click events, notecharts[video] for GIF and MP4.

Check that it works
  from notecharts import bar
  bar([3, 1, 2])                      → [the chart, live]
  You should see three bars. If the cell shows nothing, see Troubleshooting.

Where charts show
  Jupyter, JupyterLab, VS Code, Colab: as cell output.
  Scripts: chart.save("x.png"), or chart.to_html().
  Offline: NOTECHARTS_OFFLINE=1 (one line, then a link).
  Exports need a browser: one line, linking to Save as an image.

Where to start
  New to notecharts                   → Quickstart
  You know which chart you want       → Choose a chart
  You have an example from ECharts    → Start from an ECharts example
```

- **The routes go by where the reader starts,** like Bokeh's and Chart.js's
  routes by experience. They are not a feature list: that is `/why`.
- **The Agent prompt tab** installs the package and the skill, as Supabase's
  does.
- **"Check that it works"** is Sentry's verify step, shrunk to one cell.

---

## 6. The site tree

Decided before, kept, with one change from the study. Chart pages are named
by the chart, and the job moves into the description (2.3). There are 22
docs pages in four groups, read in the order a reader works: learn the tool,
draw, refine, use. Every fact has one home page.

### 6.1 The rule that prevents duplication

**Every fact has one home page.** Any other page says it in one clause, for
its own task, and links home. A fact said again in full is a bug, like code
and docs disagreeing.

Three surfaces, each with one job:

- **Site pages outside the docs show and sell:** the landing (`/`), Why
  notecharts (`/why`), Examples and Showcase (§16). Every chart has its code.
- **Docs pages teach:**
  - guides walk through a job;
  - the one concept page explains;
  - Troubleshooting fixes.
- **The reference states** every parameter, generated from the docstrings.
  Guides never list parameters; they link to them.

### 6.2 The tree

```
/                       Landing                         shows and sells; §5.1
/why                    Why notecharts                  sells with evidence; §13
/examples               Examples                        every example by chart type, mostly ECharts' converted; §16
/showcase               Showcase                        20–40 of our best, on real data; §16
/examples/<id>          One example                     the playground with that example loaded; §17
/playground             Playground                      an empty editor; shared code in #code=

/docs
  Get started
    Install                         /docs                         the docs home; §5.2
    Quickstart                      /docs/quickstart
    How a chart is built            /docs/how-a-chart-is-built    the one concept page
  Draw your data
    Get your data in shape          /docs/data
    Choose a chart                  /docs/choose-a-chart          a template, by question
    Bar charts                      /docs/bar-charts              compare categories
    Line charts                     /docs/line-charts             show change over time
    Histograms and box plots        /docs/distributions           show how values are spread
    Scatter plots                   /docs/scatter-plots           show how two measures relate
    Pie charts                      /docs/pie-charts              show parts of a whole
    Heatmaps                        /docs/heatmaps                show a grid of values
    Break a chart down by group     /docs/groups                  group=, stack=, facet=
    Start from an ECharts example   /docs/echarts-examples        JS -> Python, from_js, JS()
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

/docs/reference         generated from the docstrings
/docs/options-reference generated from ECharts' option.json (§14), later
```

**Top nav:** Docs · Reference · Examples · Playground · GitHub. Every
charting site puts its examples in the top nav. Examples and Showcase are two
tabs of one page.

**Why chart pages are named by the chart.**

- The earlier tree named them by job ("Compare categories", "Show change over
  time"), after Stripe.
- All five charting sites name them by form, and readers search by form.
- A job name fits where the reader's word is a job: "Save as an image",
  "Break a chart down by group". A chart's name is the reader's word for a
  chart.
- What the rule in AGENTS.md really guards against is module names
  ("Templates", "Exporting"), and both kinds of name avoid those.
- The job isn't lost. It is the page's description and its first sentence:
  "Bar charts: Compare a value across categories, sort the bars, turn them
  sideways and label each one."

**Why one Draw guide holds both histograms and box plots:** both answer "how
are the values spread?", on the same data, and the choice between them is
the page's choice table.

**Left out on purpose:**

- **A guide per template.** Radar has no guide; it lives in Choose a chart
  and the reference until readers ask.
- **A concept page per subsystem.** Looks, data and exports are explained in
  their guides, where the reader is when they need it.
- **An Introduction.** The landing and `/why` introduce, and the docs home
  routes.
- **Maps and animation guides,** until the cast has GeoJSON and timeline
  data. Add "Maps" and "Animate a chart" to Draw your data then.
- **"Coming from Plotly, matplotlib or Altair",** until the guides exist,
  since it is a list of links into them.

### 6.3 What each page holds

The datasets are the cast: weather (`seattle-weather.csv`), electricity
(`iowa-electricity.csv`), penguins (`penguins.json`) and temperatures
(`global-temp.csv`).

**Get started**

| Page | Holds | Data |
|---|---|---|
| Install (docs home) | §5.2 | none |
| Quickstart | As built: one chart from `read_csv` to a PNG in seven steps. Add what to try on the chart (hover, drag the zoom bar, click a legend item), and a recap before "Check your result". | weather |
| How a chart is built | A chart is its options plus settings (look, size, renderer, pixel ratio). The options' skeleton as a labelled diagram: `title`, `legend`, `xAxis`, `yAxis`, `series`, `dataset`. What a template writes (`to_python()`). Who wins: `options=` over the template, the template over the look. The same change written four ways, one marked usual. What happens at each draw. Why options stay ECharts' own. | weather |

**Draw your data.** Every chart page has the shape of §7.2.

| Page | The job, in steps | Choice table | Data |
|---|---|---|---|
| Get your data in shape | Column names, lists or dicts of columns, the index as the default x; long and wide data, with `melt`; templates never aggregate, so `groupby` first; pandas, polars, numpy and plain lists; missing values; dates; many rows; `df.plot`. Every chart page's "Before you start" links here. | long or wide | electricity, weather |
| Choose a chart | Each question → its template → its page, as a grid of thumbnails. Radar links to the reference. A chart no template draws links to Start from an ECharts example and Examples. | the grid is the page | all |
| Bar charts | Total generation by source in one year: draw bars, sort them, turn them sideways for long names, label each bar. | vertical or horizontal | electricity |
| Line charts | Daily highs, then a monthly average, then highs and lows together; date axes, gaps, a long series with a zoom bar. It starts where the Quickstart stops. | line, area or step | weather, temperatures |
| Histograms and box plots | Daily highs: a histogram, then its bins, then one box per month. | histogram or box plot | weather |
| Scatter plots | Flipper length against body mass: dots, coloured by species, sized by a third column. | colour or size for the third column | penguins |
| Pie charts | Each source's share of generation: a pie, then stacked bars over the years to show the change a pie can't. | pie or stacked bars | electricity |
| Heatmaps | Average high by month and year: a heatmap, its colour scale, its labels. | none | weather |
| Break a chart down by group | The home of `group=`, `stack=` and `facet=`. | side by side, stacked or panels | electricity |
| Start from an ECharts example | The JS → Python table (§14.3); paste an example into `from_js()`; swap its data for a DataFrame; edit the result. | template or example | an ECharts gallery example, then weather |

**Refine it**

| Page | Holds | Data |
|---|---|---|
| Change the look | The nine looks, one chart in each, light and dark, described by what you see. `theme=` for one chart, `set_defaults` for all of them (also sizes). `theme()` to adjust one. | weather |
| Choose colours | Palettes by kind (categorical, sequential, diverging); `palette=` on a template; `palette()` and `gradient()` for any colour option; `browse_palettes()`; the default's colour-vision safety. | electricity |
| Add titles, labels and notes | Title and subtitle, axis names and units, data labels, a formatter with `JS()`, reference lines and bands, the tooltip. All through `options=`, linking to Change any part. | temperatures |
| Change any part of a chart | Print a template's options with `to_python()`, find the key in the ECharts docs, change it. Choices: `options=` (usual), `chart.options[...]`, `with_options()`, `Chart({...})`. Check: an unknown key draws nothing, a near miss warns. | weather |

**Use it**

| Page | Holds | Data |
|---|---|---|
| Save as an image | `save()` and `to_image()`; PNG, JPEG or SVG and when to use which; size and `pixel_ratio` for slides, reports and print; fonts in SVG; the browser (found by itself, `install_browser()`, Linux libraries). | weather |
| Make a GIF or video | GIF, MP4 and WebP; what is recorded; `fps`; `duration` for endless motion; ffmpeg and the `video` extra. | temperatures |
| Put it in a web page | `to_html()` for a fragment; `page=True` or `save("x.html")` for an offline page; size in a page; a strict CSP; when to use `to_js()`. | weather |
| React to clicks | `chart.widget()`, `on_click`, redrawing from Python; the `widget` extra. | penguins |

### 6.4 Where each fact lives

| Fact | Home | Others say one clause and link |
|---|---|---|
| Install commands, extras, offline | Install | Quickstart, Troubleshooting, Put it in a web page |
| Exports need a browser | Save as an image | Install, GIF or video, Troubleshooting |
| Column references, long and wide, never aggregates | Get your data in shape | every chart page's "Before you start" |
| `group=`, `stack=`, `facet=` | Break a chart down by group | Pie charts (stacked bars), Choose a chart |
| `options=`, `chart.options`, `with_options` | Change any part of a chart | Quickstart, Add titles, the templates' reference |
| What "options" means; who wins | How a chart is built | everywhere the word first appears on a page |
| JS → Python, `from_js`, `JS()` | Start from an ECharts example | Add titles (formatter), reference `JS` |
| Looks, `theme()`, `set_defaults` | Change the look | Quickstart, landing |
| Palettes | Choose colours | Change the look |
| Size, `pixel_ratio` | Save as an image | Change the look, web pages |
| The drawing pipeline, compression | How a chart is built | `/why` (with numbers) |
| Which chart for which question | Choose a chart | landing, Install |
| What every parameter means | the reference | guides, in one clause for their task |

### 6.5 From the current pages

| Today | Becomes |
|---|---|
| Introduction | removed; its routes go to Install, its feature talk to `/why` |
| Installation | Install, the docs home (§5.2) |
| Quickstart | Quickstart, plus "try this" and a recap |
| How notecharts works | How a chart is built |
| Templates | Choose a chart, Get your data in shape, Break a chart down by group |
| ECharts options | Change any part of a chart, Start from an ECharts example |
| Data | Get your data in shape |
| Looks | Change the look |
| Colour | Choose colours |
| Exporting | Save as an image, Make a GIF or video, Put it in a web page |

Old URLs redirect. Nine pages are new: the six chart pages, Add titles,
React to clicks and Troubleshooting.

---

## 7. Page shapes

Each kind of page has one shape, so a reader learns it once. The kinds are in
AGENTS.md §6. This section adds what the study showed.

### 7.1 Every page

1. **Title,** in the reader's words (§6.2).
2. **One sentence that says the outcome,** as the page's description, shown
   under the title. It is not about the library, and it never starts with
   "Learn".
3. **A routing note when a reader may be on the wrong page,** one line at
   most:
   - Sentry: "Using a framework?"
   - ours, on Bar charts: "Comparing groups of bars? See Break a chart down by
     group."
4. **The content.**
5. **Next:** two or three jobs, by name.

There is nothing between the title and the content: no banner, no agent
notice, no "New" announcement. Version marks go on the section they mark.

### 7.2 A chart page (Draw your data)

This is the ladder every charting site uses, in the shape of a Stripe guide:

1. **The finished chart and its code.**
2. **Choose:** a small table when there are ways to draw it (vertical or
   horizontal; line, area or step), with the usual one marked. Like Stripe's
   option cards, it states facts: what each shows best, and what it costs.
3. **Before you start:** the data as a table (5 rows), its shape in one
   sentence, and a link to Get your data in shape.
4. **Steps** with imperative headings, simple first, each building on the
   last ("Draw the bars", "Sort them by value", "Turn them sideways", "Label
   each bar").
5. **Check your chart:** what the reader should see, and the one mistake this
   chart invites ("If a bar is twice as tall as expected, a category repeats:
   aggregate first").
6. **Optional steps.**
7. **Reference,** the way every Plotly chart page ends: the template's entry
   and the ECharts series options it writes.
8. **Next.**

### 7.3 The quickstart

As built. From Bokeh, add two things:

- **"Try this" on the first chart:** hover for the tooltip, drag the zoom
  bar, click a legend item.
- **A recap** of the steps, one line each, before "Check your result".

### 7.4 The concept page

It opens with the reader's problem, as ECharts' Chart Container and Dataset
pages do. Then, in the order Plotly and Chart.js found readers need:

1. the skeleton;
2. the bridge from template to dict (`to_python()`);
3. who wins;
4. the same change written four ways;
5. finding a key.

It is the only page that defines "options" at length. Every other page links
there on the word's first use.

### 7.5 Budgets

- A guide's prose stays under about 1,500 words. Past that, split it by job;
  no site studied reads well past 30k characters.
- One chart per step, at the guide's one height (§12.5).
- A choice is tabs on one page (2.7). A second page only if the steps
  themselves differ.

---

## 8. Wording

The rules in AGENTS.md §6 hold: the reader as subject, a purpose on every
action, reasons, limits, numbers, no words about ourselves. The study adds
these:

- **One name per thing, everywhere.** The sidebar label, H1 and URL words
  agree, and a term means one thing on every page. This is everyone's
  weakness (2.3). A test in `tests/test_site.py` checks that each page's
  sidebar label equals its title.
- **Define "options" once,** in How a chart is built, and use one word after
  that.
  - Write "options" or "the options dict". Never config, spec or attributes;
    settings are `theme`, `width` and the rest.
  - Use "ECharts" only where it points somewhere: the docs a key is looked up
    in, or the gallery an example comes from. "Built from ECharts options"
    becomes "a single options dict".
- **Each parameter comes with its purpose for this task and its unit,** then
  a link (Bokeh, Stripe): "Set `pixel_ratio=2` to draw at twice the size, for
  print."
- **Show the short form with the explicit one,** and say when to use the
  explicit one (Bokeh): "`x=` takes a column name; pass the values themselves
  when the data isn't a DataFrame."
- **Mark the usual way** wherever two ways are shown (Plotly's "recommended").
  Use the word "usually", not a badge.
- **Gotchas go where a reader trips,** as one sentence, not a box (Chart.js):
  "Unknown keys pass quietly: a typo close to a real key warns, a wrong one
  draws nothing."
- **"New in 0.x"** on the section or reference entry it marks, in one style.
- **Words to avoid:**
  - in descriptions: "Learn", "Learn more", "This page";
  - in prose: "Let's", and "we" as the library's voice;
  - "Congratulations".
- **The sidebar rule in AGENTS.md changes** from "Navigation names jobs, not
  modules" to: *Navigation uses the reader's words: a job ("Save as an
  image") or a chart's name ("Bar charts"), never a module ("Exporting",
  "Templates").* This waits for agreement (§18).

---

## 9. The reference

The content is right: it is generated from the docstrings, with one style. All
eight sites agree on keeping it separate and uniform. What's left is layout
and links.

### 9.1 Two columns, examples beside parameters

Supabase's and Stripe's layout. Sentry and Chart.js show the same uniformity
in table form.

```
┌ bar() ──────────────────────────── (sticky) ┐
│ Draw bars that compare a value     │ [Basic] [Side by side] [Stacked]     │
│ across categories.                 │ [Sideways] [Labels] [Faceted]        │
│ Guide: Bar charts                  │ ┌ code ─────────────────────────┐   │
│                                    │ │ bar(df, x="source", y="net")  │   │
│ • Nothing is summed or averaged:   │ └───────────────────────────────┘   │
│   aggregate repeated rows first.   │ ┌ chart (live) ──────────────────┐  │
│                                    │ │  ▇ ▇▇ ▇                        │  │
│ bar(data, x, y, *, group, stack,   │ └────────────────────────────────┘  │
│     horizontal, facet, …style)     │ ▸ Data      ▸ Options (to_python()) │
│                                    │ Open in playground   Copy            │
│ Parameters                         │                                      │
│  data   DataFrame · dict · None    │                                      │
│  stack  bool = False   ◂ Stacked   │                                      │
│  ▸ Style keywords: title, theme,   │                                      │
│    palette, width, height, options │                                      │
└────────────────────────────────────┴──────────────────────────────────────┘
```

- **Named example chips.** The docstrings already caption every example; the
  chip takes the caption's first words.
- **The chart is the response,** with two folded panels: **Data** (the
  example's DataFrame as a table) and **Options** (what `to_python()` prints).
- **Parameters point at their example** ("◂ Stacked" selects that chip).
- **The six style keywords fold into one row** that links to a single
  section. The docstrings keep their full text; only the page folds it.
- **A one-line signature,** with the full one a click away.
- **"Guide:"** at the top, not the bottom, as the line back into the docs
  (Altair's "Learn more in these related doc sections").
- **On phones** the right column drops below each section, as Supabase's
  does.

### 9.2 Links both ways

- **Guides link every parameter they name to its reference anchor,** the way
  Stripe does. Our component should do it from the name, so a writer can't
  forget.
- **Reference entries link to their guide** ("Guide:", already checked by
  `tests/test_site.py`).
- **Examples and Showcase entries link to the chart page and the reference entries** they
  use.

### 9.3 Never a blank box

Build a static SVG poster of every example at build time, and show it until
ECharts draws. The same posters give the Examples thumbnails, Choose a chart's
grid and Open Graph images.

---

## 10. Troubleshooting

Every site studied does this badly (§3). It is the cheapest place to be
better than all of them.

- **One page,** `/docs/troubleshooting`. Each entry's heading is the symptom
  in the reader's words, or the error's first line, as they see it:
  - "The cell shows nothing"
  - "OSError: no browser found"
  - "Fonts look different in the PNG"
  - "A key does nothing"
  - "OptionWarning: did you mean…"
  - "The line zigzags"
  - "The chart is slow to draw"
- **Each entry has three parts:** the cause in one sentence, the fix as code,
  and how to check it worked. Sentry's page has none of this structure, and
  ECharts' Q&A ("Check your spelling") has it in miniature.
- **The anchors are stable,** and notecharts' own errors link to them.
  - The `OSError` for a missing browser, a missing ffmpeg and the offline
    cache message each end with the URL of their entry.
  - No site studied does this. It turns an error into the page that fixes
    it.
  - It is a code change, so it goes in its own commit with a test that each
    URL's anchor exists.
- **A guide's "Check your chart"** handles that chart's mistakes, and links
  here only for problems that cross guides.

---

## 11. The page shell and the reader's path

Most of this comes from Fumadocs. What to have, from 2.7:

| Element | Status | Notes |
|---|---|---|
| Top nav: Docs, Reference, Examples, Playground, GitHub | partly | Add Examples when it exists (§16) |
| ⌘K search | ✓ | A scoped tab for the options reference later |
| Ask AI, copy as Markdown, open in ChatGPT or Claude | ✓ | In the header row beside the title, never as a banner |
| `.md` pages, `llms.txt` | ✓ | |
| Breadcrumbs | ✓ | |
| On this page | ✓ | |
| Last updated, from git | ✓ | |
| Previous and next | ✓ | Follows the sidebar order of §6.2 |
| Edit on GitHub | add | One link in the footer of every page (Plotly, ECharts) |
| Install box with a variant menu | add | Docs home and Quickstart (Sentry) |
| `pandas · polars` tabs that persist across pages | add | Where code differs; the way Supabase's language choice persists |
| Data tables before charts | add | A `Data` component reading the cast (Supabase's `Data` tab) |
| Version marks | add | "New in 0.x" in one style |
| "Was this helpful?" | later | A prefilled GitHub issue, no server |

**The reader's path:**

```
Landing  → Install (docs home) → Quickstart → a chart page → Change any part / Save as an image
         ↘ Showcase or Examples → /examples/<id> (code, chart, playground) → its chart page or reference entry
Search   → any page; Troubleshooting from any error message
```

Every page ends in Next, every chart page in Reference, and every reference
entry starts with Guide. A reader never hits a dead end.

---

## 12. Design guidelines

Written 2026-12-19. AGENTS.md holds the rules and points here for the
reasons. The study confirms them: Stripe, Sentry and Supabase are calm pages
with one accent, 16 px body text and the product's output as the only
colour. The site should look like its content: charts and code on a calm
page. Every rule below removes something; when in doubt, leave it out.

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
  own. `components.css` today has nine sizes (0.7 to 0.92 rem), each a few
  pixels off the next, which reads as noise, not hierarchy.
- **Nothing under 14 px.** Not captions, keyboard hints, tab labels or
  footnotes. If a thing doesn't earn 14 px, remove it.
- **Two weights:** 400 for text, 600 for headings and the one primary
  button. Fumadocs' own 500 in the sidebar stays.
- **No eyebrows:** no small line above a heading, no kickers, no all-caps or
  letter-spaced labels. What an eyebrow would say goes in the sentence under
  the heading, or nowhere.
- **Sentence case** for every heading, button, tab and link.
- **Tight tracking only at display sizes.**
- **Prose at 60 to 75 characters a line;** line height 1.6 for body, 1.2 for
  headings.
- **Monospace only for code and literal values.**
- **No italics for emphasis.** Rewrite the sentence instead.

### 12.2 Colour

- **Two text colours:** ink and ink 2. Grey 400 (`--nc-ink-3`) is for rules,
  gutters and code comments, never for text a reader must read: it is 2.3:1
  on the light page and 4.1:1 on dark.
- **All text at 4.5:1 or more,** in light and dark.
- **Orange once per view:** the primary button or the focus ring, and never
  as text on a light surface.
- **Colour lives in the charts.** No tinted sections, gradients, glows,
  coloured borders or highlight boxes. The sunset ramp appears only in the
  wordmark.
- **Callouts are rare and plain:** a thin rule and a one-word label, no fills
  or icons. More than two on a page is too many.

### 12.3 Space and surfaces

- **A spacing scale of 4, 8, 16, 24, 48 and 80 px:**
  - 8 or 16 inside a component;
  - 16 between paragraphs;
  - 48 between sections;
  - 80 between landing sections.
- **Separate with space first, then a line, and only then a box.** Boxes are
  for what a reader acts on or reads as a unit: code, charts, the install
  box, cards that link.
- **One radius (8 px), one border (1 px), no shadows** except on popovers and
  the search dialog.
- **No box inside a box.**
- **One content width per kind of page:** prose at its measure, examples and
  tables at the full width.

### 12.4 Components

- **Two button kinds:** filled and outlined, with one filled per view.
- **Icons only where they act:** copy, search, theme, external link, menu.
- **No badges except "New in 0.x",** in one style. The look buttons are
  controls, not badges.
- **No emoji, illustrations or stock images.** The only pictures are charts
  notecharts drew, and editor screenshots where unavoidable.
- **Labels are verbs or destinations:** "Copy", "Run", "Open in playground",
  "Save as an image". Never "Learn more", "Click here" or "→" alone.
- **Tables for comparisons, lists for sequences, prose for reasons.** No
  grids of icon, title and blurb.

### 12.5 Charts on the page

- **Charts are the only visual,** and nothing decorates them.
- **Every chart has its code beside or above it,** and the code runs as shown.
- **One height per context:** guide examples, example cards and the landing
  hero.
- **Thumbnails are drawn for their size,** with axis labels hidden rather
  than shrunk below 14 px.
- **Never a blank box** (§9.3).

### 12.6 Motion

- **No entrance animations,** parallax, scroll reveals or animated counters.
- **Hover and focus changes only,** at 150 ms or less.
- **The charts' own animation is the only motion,** and it respects
  `prefers-reduced-motion`.

### 12.7 Both modes, every size

- **Light and dark are equals.** Each page is checked in both before it
  ships.
- **Phones get the same content,** in one column with nothing hidden. Tap
  targets are at least 40 px tall.
- **A visible focus ring** (orange) on everything that takes focus.

### 12.8 What breaks these today

| Where | What | Fix |
|---|---|---|
| Landing hero | An eyebrow: "Python · Apache ECharts 6 · Jupyter, VS Code, Colab" | Remove it; where it runs is its own section |
| Landing | `text-xs` (12 px) on the install tabs, the skill note, the look buttons and the licence line | 14 px, or remove the skill note |
| `components.css` | Nine font sizes from 0.7 to 0.92 rem; the playground's `kbd` at 0.7 rem | Map each to 14 or 16; drop the `kbd` hint or show it at 14 |
| Landing and components | Weights 500 and 600 mixed for the same roles | 400 and 600 |

### 12.9 Keeping them

- **Sizes, colours, radius and spacing are tokens** in `tokens.css`, or
  Tailwind's matching steps (`text-sm`, `text-base`, `text-xl`, `text-2xl`).
- **A test in `tests/test_site.py`** fails on `text-xs`, any `font-size` under
  0.875 rem, `uppercase`, `tracking-wide*` and `font-bold` in `src/`,
  `components/` and `styles/`.

---

## 13. A "Why notecharts" page

Planned before, after ECharts' feature page and Chart.js's "Why Chart.js".
The study sharpens it: the persuasive part of Chart.js's page is where it
admits a cost, and the weak part of ECharts' page is that nothing on it can
be checked.

- **It lives outside the docs** at `/why`, linked from the landing.
- **Every claim shows its evidence:** a chart, the code, or a measured
  number.
- **Every picture is a notecharts chart,** drawn at build.
- **Each section ends in a link to the guide that does it.**
- **Numbers are generated** by a build script (`tooling/why.py`). Timings
  carry the machine and the date.
- **Each section states its cost,** as Chart.js does:
  - charts need a browser to export;
  - libraries come from a CDN unless you're offline;
  - canvas charts can't be styled with CSS;
  - templates never aggregate.

**Sections,** in the order a reader deciding asks:

| Section | Evidence |
|---|---|
| A DataFrame in, a chart out | A `df.head()` table beside the chart; three calls, three charts |
| All of ECharts, as a dict | Template → `to_python()` → the edited chart; the count of option keys |
| Interactive where you read it | One live chart with "try this" labels; the click-event cell |
| Small notebooks | 100k timestamps: 4.6 MB as JSON → 170 KB; a 3-bar notebook 26 → 16.5 KB; about 12 KB per chart |
| Large data on canvas | A live 20k-point scatter (845 KB JSON → 401 KB); draw times *to be measured* |
| Looks, not defaults | One chart in nine looks, light and dark |
| Colour that holds up | Palette strips; the default simulated for deuteranopia, worst ΔE 11 |
| Exports that match the screen | A GIF made by `save()`; 0.7 s per export with the shared browser; SVG fonts 45 KB against 1.5 MB |
| Mistakes caught early | A completion popup; the warning for `itemstyle`; 0.2 ms per chart |
| Code both ways | A JS gallery example → `from_js` → the chart |

**Before publishing:**

- Measure canvas draw times for 20k, 100k and 1M points, in a named browser
  on a named machine. No number, no claim.
- Re-run the export and font numbers on a release.

---

## 14. How much of ECharts to host

ECharts' docs (`apache/echarts-doc`) and examples (`apache/echarts-examples`)
are Apache-2.0, so adapted copies are allowed with attribution. "Apache
ECharts" is a trademark: nothing may suggest the project endorses us.

| Part | Decision | Why |
|---|---|---|
| **Option reference** | Host it, generated, in Python syntax (§14.1) | Readers need it constantly; we already download `option.json` for `option.pyi` |
| **Examples** | Measure how many convert first; host only verified ones (§14.2) | A broken example teaches less than a link |
| **Handbook** | Write one page of our own, link to theirs (§14.3) | Its concepts are covered by our guides; what's missing is how to read it from Python |
| **API, events** | Link only | JS instance methods don't apply; clicks have their own guide |

### 14.1 Option reference

A generated section, `/docs/options-reference/…`, with one page per
component and series type (about 60). It is built from the `option.json`
that `scripts/generate_option.py` reads, at the version pinned in
`_assets.py`. Each entry has:

- **the key path as Python** (`{"series": [{"type": "bar", "label":
  {"position": …}}]}`), with a copy button;
- **ECharts' text:** type, default, allowed values, description;
- **columns for "can be a JS function" and "can be a list",** after
  Chart.js's Scriptable and Indexable;
- **"On echarts.apache.org ↗",** plus one attribution line per page.

Search gets a scoped tab, so that ten thousand keys don't bury the guides.

### 14.2 Examples

Decided: convert them by script, verify them automatically, and publish
those that pass as the Examples section. §16 has the plan.

### 14.3 The page only we can write

ECharts' handbook never defines `option`, and everything in it is JavaScript.
Start from an ECharts example (§6.3) holds the table that lets a Python
reader use the whole handbook:

| In the ECharts docs | In notecharts |
|---|---|
| `var option = {...}; myChart.setOption(option)` | `Chart({...})`, or a template |
| `true`, `false`, `null` | `True`, `False`, `None` |
| `formatter: function (p) {...}` | `JS("function (p) {...}")` |
| `echarts.registerMap('x', geoJson)`, then `map: 'x'` | the GeoJSON itself as `map` |
| `echarts.init(dom, 'dark')`, `registerTheme` | `theme="dark"`, `theme(...)` |
| `echarts.init(dom, null, {width, height})` | `width=`, `height=` |
| `dataset: {source: [...]}` | a DataFrame as `source` |
| `new Date(...)`, timestamps | `datetime`, pandas timestamps |
| `myChart.resize()` | nothing: charts resize with their cell |
| an example from the gallery | `from_js("...")` prints it as Python |

---

## 15. The rewrite: what makes it exemplary

§5–§14 say what each part of the site should be. This section says how the
site is built and what it is for, if it is redone from the ground up.

### 15.1 One thing to be best at

Each site studied is best at one thing:

- Stripe walks the reader through a job;
- Plotly has a page for every chart;
- Supabase shows the data beside every example.

Ours should be **the place a Python user reads ECharts.**

- ECharts' own docs are all JavaScript and never say what an option is.
- We already hold the whole option tree (`option.json`, `option.pyi`) and a
  playground that runs Python in the browser.
- No one else can show every ECharts key as a Python dict path, with its
  docs and a live example to edit.

The guides teach notecharts. The options reference (§14.1) and the examples
(§16) are what make the site worth bookmarking.

### 15.2 One set of examples

Today an example is a code block inside a page. The examples pages, the reference
and the guides would each have to copy it. Instead:

- **Each example is one file,** `docs/examples/<id>.py`. A short header says
  its title, chart family, dataset, the API it uses, the guide it belongs
  to, whether it is in the Showcase, and its source (an ECharts example's
  name and licence, for converted ones).
- **Each file is complete on its own.** It runs from a fresh interpreter, so
  it opens in the playground alone (§17.1, bug 3). A guide step that builds
  on the last one marks where its new lines start (`# ---`). The page shows
  only those lines, with "Show all code" for the rest.
- **The build runs each file once** and keeps:
  - the chart's payload in every look, with dark twins;
  - an SVG poster and a thumbnail;
  - what `to_python()` and `to_js()` print;
  - the first rows of its data;
  - its playground URL.
- **Pages include examples by id:** `<Example id="bar-sorted" />`.
- **Everything else reads the same files:** the guides, the reference's
  examples, Examples and Showcase, the Choose a chart grid, Open Graph
  images and the skill's recipes.

Duplication stops being something to police. A chart exists once and shows
up wherever it belongs.

### 15.3 One place per reader

| Reader | Page | Its one job |
|---|---|---|
| Deciding whether to use it | Landing, `/why`, Showcase | Show what it does, with code and measured numbers |
| First chart | Install, then Quickstart | Reach a saved chart and check it worked |
| Doing a job | Chart pages, Refine it, Use it | Walk through to a result they can see |
| Looking something up | Reference, options reference | State every parameter and every ECharts key |
| Wanting a chart like one they've seen | Examples | Show every chart ECharts can draw, as Python |
| Something broke | Troubleshooting | Symptom, cause, fix; our error messages link here |
| Upgrading | Releases | Generated from GitHub releases, with "New in" marks pointing back to pages |

The tree is §6.2's, plus **Releases**, at the end of the docs sidebar. Every
site studied has release notes or a changelog: Bokeh's Releases, ECharts'
What's New and Chart.js's Migration.

### 15.4 Every example teaches

An example on any page sits in one frame:

```
┌ code ─────────────────────────────────────────────┐
│ bar(df, x="source", y="net_generation")           │
├ chart (live) ─────────────────────────────────────┤
│  ▇ ▇▇ ▇                                           │
├───────────────────────────────────────────────────┤
│ [Data] [Options] [Looks]        Open in playground │
└───────────────────────────────────────────────────┘
```

- **Data:** the table it was drawn from.
- **Options:** the dict the template wrote (`to_python()`). This is the
  bridge from templates to ECharts, on every chart, so the question of what
  options are is answered where it comes up.
- **Looks:** the same chart redrawn in each look.

### 15.5 Docs checked like code

The build fails on:

- a block that doesn't run;
- a broken link or anchor;
- a sidebar label that differs from the page's title;
- a word from the banned list;
- a guide over its length budget (§7.5);
- a font size or colour that isn't a token (§12.9);
- a parameter named in a guide without a link to its reference entry.

**Then the cold-reader test,** for every guide. Give a fresh agent only that
page and the dataset, and see whether it reaches the page's "Check your
chart". If it can't, the page is missing a step. Pages as good as Stripe's
come from testing them, not from talent.

### 15.6 Left out on purpose

- **Versioned docs before 1.0.** "New in" marks are enough. Sentry's sidebar
  shows what keeping old versions costs.
- **Custom design** beyond Fumadocs, our colours and fonts, the scrollbars and
  §12.
- **Video, illustrations, and a hand-picked feature list.** Charts are the
  only pictures.
- **A chatbot of our own.** Fumadocs' Ask AI and the `.md` pages are enough.
- **A separate home page for the docs.** Install is the docs home. The
  landing and `/why` introduce.

---

## 16. Examples and showcase

Decided 2026-12-19: convert ECharts' examples to Python where they convert,
and split the examples into two parts:

- **Examples:** everything, by chart type, the way ECharts' examples page
  does it;
- **Showcase:** a few of our best, like the `examples/` folder.

Every large charting site has a large examples page, and readers expect one.

### 16.1 Why convert ECharts' examples

- **They test our first principle.** AGENTS.md says examples from the ECharts
  docs and gallery must work unchanged. A few hundred converted examples
  check that on every build. Kept in the slow tests too, they catch an
  ECharts upgrade that breaks it.
- **They answer "can it draw this?"** for all of ECharts, not just the eight
  templates.
- **They feed the rest of the plan:**
  - the options reference links each key to examples that use it;
  - Start from an ECharts example gets a long list to point at.
- **The licence allows it.**
  - The examples are Apache-2.0. Each page says "Adapted from the Apache
    ECharts example *X*" and links the original, and a NOTICE covers the
    rest.
  - Nothing may suggest the ECharts project endorses us.
  - Data files are checked one by one, since some come from third parties.
    One without clear terms is linked, not copied.

### 16.2 How

1. **Measure first.** A script runs `from_js()` on every example in
   `apache/echarts-examples`, at the pinned ECharts version, and sorts each
   into one of four buckets:
   - it converts as it is;
   - it converts once `$.get(ROOT_PATH + '/data/...')` becomes
     `pd.read_json(url)`, with the URL pointing at the data on jsDelivr;
   - it converts with formatters as `JS()`;
   - it doesn't convert: `setInterval`, events, more than one `setOption`,
     `echarts.graphic` calls.

   If fewer than about a third convert, there is no Examples section. The
   effort goes to the Showcase instead.
2. **Verify automatically.** echarts-examples publishes a thumbnail of every
   example.
   - Render ours in the `echarts` look and compare it with that thumbnail by
     perceptual difference.
   - Only matching examples are published.
   - That is how hundreds get checked without anyone looking at each one.
3. **Generate the pages.** Each converted example becomes a file in the set of
   §15.2, so it gets everything that set gives.
   - The Examples index is a grid by chart type, in ECharts' order, with
     lazy-loaded thumbnails.
   - Each example has its own URL, `/examples/<id>` (§17.1).
   - One command regenerates them all after an ECharts upgrade.

### 16.3 The two parts

| | Examples | Showcase |
|---|---|---|
| Source | ECharts' gallery, converted by script | `examples/` and the skill's recipes, written by us |
| Aim | Show everything ECharts can draw | Show the best a notecharts chart can be |
| Data | Whatever the original used | The dataset cast, real data |
| Code | `from_js` output, in ECharts' style | Idiomatic: templates where they fit, DataFrames |
| Count | Hundreds | 20–40 |
| Bar to publish | It converts and matches the original | It looks right in every look, light and dark |
| Links to | The options reference for its keys | The chart page that teaches it |

They are two tabs of one page, under Examples in the top nav. Showcase comes
first, since it is the better first impression.

### 16.4 Risks

- **Weight:** hundreds of live charts on one page would be heavy. The index
  shows static thumbnails, and only an example's own page draws.
- **Looks:** an example with hard-coded colours may clash with our looks. It
  still draws correctly, and the look picker includes `echarts`.
- **Code style:** converted code is literal and sometimes long. Each Examples
  page says where the code came from. The Showcase is where readers see good
  notecharts code.

---

## 17. The playground

Its mechanics stay: Pyodide in a worker that starts before React,
precompiled bytecode, and charts drawn in a sandboxed frame with `chart.js`
inlined (AGENTS.md History). What changes is around them.

### 17.1 Fixes

1. **No visible cursor.** Clicking places the cursor, but it doesn't show.
   - Cause: `components.css` styles `.cm-cursor` (an orange 2 px bar), but the
     editor doesn't load `drawSelection()`. CodeMirror falls back to the
     browser's own caret. Its base theme treats the editor as light and sets
     `caret-color: black`, on our dark editor.
   - Fix: add `drawSelection()` to the editor's extensions, so the cursor
     we styled draws.
2. **"main.py" and the Examples dropdown do nothing useful.** Drop both.
   Examples are picked from the Examples and Showcase pages, and each opens by
   its URL.
3. **The editor sometimes holds code from two or more places.**
   - Cause: `tooling/snippets.py` runs a page's blocks in one namespace, so a
     block's "Open in playground" link packs every earlier block on the page
     before its own (`run_page`), plus the prelude on reference pages.
   - Block five opens as blocks one to five stacked, with imports repeated and
     data defined twice.
   - Fix: example files that run on their own (§15.2). A link opens one
     file, all of it.
4. **Examples by URL.** `/examples/<id>` is the playground with that example
   loaded. ECharts' editor does the same with a query (`editor.html?c=area-stack`).
   A path is better than a query here:
   - each example is a prerendered page with its own title, description and
     Open Graph image, so search finds it;
   - it is short to share;
   - it works on GitHub Pages as a static file.

   `/playground` stays an empty editor, and code a reader edits and shares
   stays in `#code=`.

### 17.2 What to take from ECharts' editor

ECharts' editor has:

- Edit Code, Full Code and Option Preview tabs, and a JS / TS switch;
- Dark Mode and Decal Pattern switches, and render settings;
- Download, Screenshot and Share;
- "Chart has been generated in 222.80ms".

Ours has a file name, the Examples dropdown, Share, Run, and "ran in 32 ms".

**Take:**

- **Code tabs: Python · Options · JavaScript.** Options is what `to_python()`
  prints, so a template call shows the dict it wrote. JavaScript is
  `to_js()`, for a reader taking the chart to a web page. This is §15.4's
  bridge in the editor.
- **A look picker and a light/dark switch** above the chart, which rewrite
  `theme=` in the code, as on the landing. Add a canvas/SVG switch next to
  them, which rewrites `renderer=`.
- **"Download PNG" and "Download SVG"** under the chart. They come from
  ECharts in the frame, since Pyodide has no browser for `save()`.
- **The run time,** as we already show it.

**Leave:**

- **The JS / TS switch,** which doesn't apply to us.
- **The Full Code tab's HTML,** which `to_js()` covers.
- **The decal switch.** Decals are an option (`aria.decal`), and an example
  can set it.

### 17.3 The first chart without waiting

Python takes about 11 s to start on a cold visit (AGENTS.md History). An
example page doesn't need to wait for it.

- The chart drawn at build shows at once.
- The editor can be edited at once.
- Python starts in the background, and the status says so ("Python is
  loading; you can edit meanwhile").
- Run turns on when Python is ready.

The empty `/playground` still waits, as today.

### 17.4 Design

- **Run is the one filled button.**
- **The `Ctrl ↵` hint at 0.7 rem** breaks §12.1. Drop it, or show it at
  14 px.
- **The chart frame keeps the look's own background,** so a light look on
  the dark page shows as the chart will look in a notebook.

---

## 18. Order of work

| # | Change | Why in this order | Size |
|---|---|---|---|
| 1 | Agree the naming change (§6.2, §8) and update the sidebar rule in AGENTS.md | Every page title depends on it | S |
| 2 | Fix the design breaches and add the design test (§12.8, §12.9) | Small, and every later page inherits the result | S |
| 3 | Playground fixes 1 and 2: the cursor, the dropdown (§17.1) | Small and independent; readers hit them today | S |
| 4 | The example files and their build: payloads per look, posters, `to_python`/`to_js`, data rows; the example frame and the docs checks (§15.2, §15.4, §15.5) | Every later page is written with them | L |
| 5 | The skeleton: new sidebar and top nav, renames, redirects, the pages that only move | Gives every later page its place | M |
| 6 | The docs home (§5.2): install box with variants, the check, three routes | The first page every reader sees | M |
| 7 | The hubs: Get your data in shape, Break a chart down by group, Change any part of a chart, How a chart is built | Other pages link to them instead of explaining | L |
| 8 | The six chart pages, one per commit (§7.2), each cold-tested | The core of Draw your data | L |
| 9 | Use it, Start from an ECharts example, Add titles, labels and notes | Need the hubs | L |
| 10 | Troubleshooting, and error messages that link to it (§10) | Everyone's weakest page | M |
| 11 | The playground by URL: `/examples/<id>`, the first chart without waiting, code tabs, look picker (§17) | Needs the example files; fixes bug 3 | M |
| 12 | Showcase from `examples/` and the skill's recipes (§16) | Needs 4 and 11 | M |
| 13 | Measure `from_js` across ECharts' examples; if a third or more convert, the generated Examples section (§16.2) | Decided by the number | L |
| 14 | Choose a chart, and Releases (§15.3) | Route to pages that must exist | S |
| 15 | Two-column reference (§9.1) | The biggest layout change; best once the guides it links to exist | L |
| 16 | Landing additions (§5.1) and `/why` (§13), with measured numbers | Need the Showcase and the measurements | M |
| 17 | The options reference in Python (§14.1) | The largest generated section; links to everything before it | L |

---

## Appendix: notes per site

Things worth remembering that the sections above don't carry.

**Supabase**
- The Python reference names methods as tasks ("Fetch data") and gives every
  filter its own entry ("Column is equal to a value"): about 150 entries.
- Inline links prefill the product: "Prefill the SQL in the SQL Editor",
  dashboard links that carry `framework=nextjs`.
- Quickstarts end in "Production requirements" before "Next steps".
- Safety notes sit at the step they affect (row-level security in the
  quickstart).
- Weak: troubleshooting lives off-site as a flat list; one guide runs to 40k
  characters of per-SDK code.

**Stripe**
- Optional steps are prefixed "Optional:". Steps are tagged
  "[Client-side]" or "[Server-side]".
- The quickstart includes its own three-row test-card table; the full
  testing page is a catalogue.
- The header row on every guide holds Ask about this page, Copy for LLM,
  View as Markdown and Set up agent.
- Weak: variant pages repeat each other; error codes are one flat table; the
  agent banners sit at the top of every page.

**Sentry**
- One page skeleton for every platform and integration: Prerequisites,
  Install, Configure, Initialize, Verify, View captured data, Next steps.
- Opt-out features in the init snippet, each with a comment: "Don't need a
  feature? Remove its options from the snippet."
- Integrations are a table with an "Auto-enabled" column, in 11 categories.
- Weak: version branches (2.x notes, duplicate pages) clutter the sidebar;
  troubleshooting has no structure; the home page has about 230 links.

**Altair**
- Its overview gives an example first, then one sentence naming the model
  ("declaring links between data columns and visual encoding channels").
- Customisation compares three ways (global config, local config, encoding),
  then says "Which to Use?".
- Weak: no install command on the home page; troubleshooting 404s; one
  gallery is labelled three ways.

**Bokeh**
- Its home is a router by experience, and nothing else.
- The User guide index describes each section in one sentence, every one
  starting "Learn how to…".
- Bar charts opens with when to use the form: "useful when there is one
  value to plot for each category".
- Weak: fruit data throughout; the real tutorial lives in a separate repo.

**Plotly**
- "[Chart] in Python" titles with "How to make … with Plotly." under them:
  the most search-friendly naming of any site.
- Plotly Express comes first on each chart page, `graph_objects` below: the
  easy path, then full control.
- Weak: the Dash upsell, fundamentals filed under Examples, a 93k-character
  export page.

**Chart.js**
- The docs home routes first, with "best if you're new" on the main path,
  then gives an honest "Why Chart.js".
- Precedence is written as ordered scope lists, so a reader can check which
  setting wins.
- The step-by-step guide uses real data and measures its result (bundle
  265 KB → 208.66 KB after tree-shaking).
- Weak: samples can't be copied; the home page claims "IE11+".

**ECharts**
- How-to pages climb from simple to customised, with a live chart after
  each rung.
- Get Started warns that the page will look blank: troubleshooting at the
  moment it's needed.
- The Dataset page states its limits and when to use the alternative.
- Weak: `option` is never defined; uneven English; the feature page is
  dated and has no numbers.
