"""The docs site renders the docstrings and adds to them: every public name gets a page with every parameter,
links between pages resolve, and hand-written pages never restate a parameter."""

import inspect
import re
import sys
from pathlib import Path

import pytest

import notecharts
from notecharts import Chart

DOCS = Path(__file__).parents[1] / 'docs'
sys.path.insert(0, str(DOCS / 'tooling'))
import reference  # noqa: E402
import snippets  # noqa: E402
import sync_docstrings  # noqa: E402  (on the path through reference)

# Releases is written on GitHub and the options reference by ECharts, so their words aren't ours to check.
GUIDES = [p for p in (DOCS / 'content' / 'docs').rglob('*.mdx')
          if not {'reference', 'options-reference'} & set(p.parts) and p.name != 'releases.mdx']


def test_every_public_name_and_method_has_a_page():
    assert set(notecharts.__all__) <= set(reference.NAMES)
    methods = {m for m, f in vars(Chart).items() if not m.startswith('_') and inspect.isfunction(f)}
    assert methods <= set(reference.CHART_METHODS)
    assert len({reference.slug(name) for name in reference.NAMES}) == len(reference.NAMES), 'two pages at one address'


@pytest.mark.parametrize('name', reference.NAMES)
def test_each_page_carries_every_parameter_its_docstring_documents(name):
    obj = reference.resolve(name)
    args = sync_docstrings.sections(reference.doc_of(name, obj)).get('Args', [])
    page = reference.page(name)
    for param in sync_docstrings.entries(args):
        assert f'\n### {param}\n' in page.replace('\\_', '_'), param  # a heading, so the contents list it


@pytest.mark.parametrize('name', reference.NAMES)
def test_each_example_tab_has_a_name_and_code(name):
    tabs = re.findall(r'<Chip label=\{(.*?)\}>\n(.*?)</Chip>', reference.page(name), re.S)
    assert len({label for label, _ in tabs}) == len(tabs)
    for label, content in tabs:
        assert '```python' in content and not re.search(r'http|Example \d', label), label


def test_docstring_text_becomes_mdx():
    assert reference.inline('like bar() does') == 'like [`bar()`](/docs/reference/bar) does'
    assert reference.inline('works with group= and "light"') == 'works with `group=` and `"light"`'
    assert reference.inline('such as {"yAxis": {"name": "USD"}}.') == 'such as `{"yAxis": {"name": "USD"}}`.'
    assert reference.inline('a <div> and {braces}') == r'a \<div\> and \{braces\}'


def test_each_sibling_a_docstring_names_gets_its_own_card():
    page = reference.page('theme')
    assert re.findall(r'<Card title="(.*?)" href="(.*?)">', page) == [
        ('set_defaults', '/docs/reference/set-defaults'),
        ('Chart.with_options', '/docs/reference/chart-with-options'),
        ('palette', '/docs/reference/palette')]


@pytest.mark.parametrize('name', reference.NAMES)
def test_each_docstring_links_to_a_guide_that_exists(name):
    # help() readers get one line to the site; it must name a guide page, and section, that is there.
    urls = re.findall(r'^Guide: (\S+)$', reference.doc_of(name, reference.resolve(name)), re.M)
    assert len(urls) == 1, 'one "Guide: <url>" line, before the first section'
    assert urls[0].startswith(reference.SITE + '/docs/'), f'the site is served at {reference.SITE}'
    assert reference.guide(urls[0]), urls[0]


def test_errors_link_to_troubleshooting_entries_that_exist():
    anchors = [anchor for path in (DOCS.parent / 'notecharts').glob('*.py')
               for anchor in re.findall(r'\{TROUBLESHOOTING\}([\w-]+)', path.read_text(encoding='utf-8'))]
    assert len(anchors) == 4, 'a missing browser, a missing ffmpeg, a failed download and show() without a browser'
    for anchor in anchors:
        assert reference.guide(f'{reference.SITE}/docs/troubleshooting#{anchor}'), anchor


def test_guide_links_become_site_links():
    url = reference.SITE + '/docs/looks#adjusting-a-look'
    assert reference.inline(f'Guide: {url}') == 'Guide: [Change the look: Adjusting a look](/docs/looks#adjusting-a-look)'


def test_site_charts_fill_their_box_unless_they_set_a_height():
    import snippets
    unset, tall = Chart({}), Chart({}, width=600, height=640)
    assert snippets.site_height(unset) == snippets.SITE_HEIGHT
    assert snippets.site_height(tall) == '640px'
    assert snippets.drawn(tall)['height'] == '640px'


def test_guides_link_only_to_reference_pages_that_exist():
    slugs = {reference.slug(name) for name in reference.NAMES} | {''}
    for path in GUIDES:
        for slug in re.findall(r'/docs/reference/?([\w-]*)', path.read_text(encoding='utf-8')):
            assert slug in slugs, f'{path.name}: /docs/reference/{slug}'


def test_guides_leave_parameters_to_the_reference():
    # A parameter's meaning lives in its docstring; a guide links to it instead of writing it again.
    for path in GUIDES:
        assert '<Param ' not in path.read_text(encoding='utf-8'), path.name


SITE_STYLES = [p for d in ('src', 'components', 'styles', 'adapters') for p in (DOCS / d).rglob('*')
               if p.suffix in {'.astro', '.tsx', '.ts', '.css'}]
OFF_SCALE = [
    (r'(?<!--)\btext-xs\b', 'text under 14 px'),
    (r'font-size:\s*0?\.(?:[0-7]\d*|8[0-6]\d*)rem', 'a font size under 0.875rem'),
    (r'font-size:\s*(?:[0-9]|1[0-3])px', 'a font size under 14 px'),
    (r'\buppercase\b|text-transform:\s*uppercase', 'all-caps'),
    (r'\btracking-wide|letter-spacing:\s*0?\.\d', 'letter-spaced labels'),
    (r'\bfont-(?:bold|medium|light)\b|font-weight:\s*(?!400|700)\d+', 'a weight other than 400 and 700'),
    (r'(?<!\.)\brounded\b|\brounded-(?!full \{ border-radius: 0)|border-radius:(?!\s*0;)', 'a round corner'),
    (r'box-shadow|(?<!--)\bshadow-', 'a shadow'),
]


@pytest.mark.parametrize('path', SITE_STYLES, ids=lambda p: p.name)
def test_site_styles_stay_on_the_design_scale(path):
    # AGENTS.md "The docs site's design": nothing under 14 px, two weights, square corners, no shadows.
    text = path.read_text(encoding='utf-8')
    for pattern, what in OFF_SCALE:
        found = re.search(pattern, text)
        assert not found, f'{path.name}: {what} ({found and found.group()})'


def test_the_sites_colours_are_the_brands():
    sys.path.insert(0, str(DOCS.parent / 'scripts'))
    import brand
    css = (DOCS / 'styles' / 'tokens.css').read_text(encoding='utf-8')
    light, dark = ({name: value for name, value in re.findall(r'--nc-([\w-]+): (#\w+);', block)}
                   for block in css.split('.dark {')[:2])  # then code's
    for tokens, colours in ((light, brand.LIGHT), (dark, brand.DARK)):
        assert [tokens[name] for name in ('paper', 'ink', 'muted', 'blue', 'teal')] == [
            colours[name] for name in ('paper', 'text', 'muted', 'blue', 'teal')]
    assert f'--nc-ink) {brand.LINE:.0%}' in css
    for path in SITE_STYLES:  # and no other file makes a colour of its own
        if path.name != 'tokens.css':
            found = re.search(r'#(?:[0-9a-f]{6}|[0-9a-f]{3})\b', path.read_text(encoding='utf-8'))
            assert not found, f'{path.name}: {found[0]}'


@pytest.mark.parametrize('path', sorted((DOCS / 'src' / 'pages').rglob('*.astro')), ids=lambda p: p.name)
def test_page_grids_and_tables_fit_a_phone(path):
    # A grid's implicit column is as wide as its widest code line: the landing page was 604 px wide on a 375 px phone.
    text = path.read_text(encoding='utf-8')
    for classes in re.findall(r'class=(?:"|\{`)([^"`]*:grid-cols-[^"`]*)', text):
        assert 'grid-cols-1' in classes.split(), classes
    assert text.count('<table>') == len(re.findall(r'overflow-x-auto">\s*<table>', text)), 'a table scrolls in its own box'


def test_readme_code_runs_from_top_to_bottom(monkeypatch):
    # The Save example once used a chart no line above it had made.
    import pandas as pd
    tables = {'global-temp.csv': {'year': [1880, 1881], 'temp': [-0.2, 0.1]},
              'seattle-weather.csv': {'date': ['2015-01-01', '2015-01-02'], 'temp_max': [5.6, 6.1]}}
    saved = []
    monkeypatch.setattr(pd, 'read_csv', lambda url, **_: pd.DataFrame(tables[url.rsplit('/')[-1]]))
    monkeypatch.setattr(Chart, 'save', lambda self, path: saved.append(path))
    monkeypatch.setattr(Chart, 'show', lambda self: None)
    blocks = re.findall(r'^```python\n(.*?)^```', (DOCS.parent / 'README.md').read_text(encoding='utf-8'), re.M | re.S)
    backend = pd.options.plotting.backend
    try:
        exec('\n'.join(blocks), {})
    finally:
        pd.options.plotting.backend = backend
    assert saved == ['temperature.png', 'temperature.gif']


def test_every_chart_on_the_site_has_a_name():
    # Charts draw when scrolled to, so ECharts' own label comes too late, and says nothing of a chart without a title.
    for path in [*(DOCS / 'src').rglob('*.astro'), *(DOCS / 'components').rglob('*.tsx')]:
        text = path.read_text(encoding='utf-8')
        for tag in re.findall(r'<nc-chart\s.*?(?:/>|</nc-chart>)', text, re.S):
            assert 'aria-label=' in tag or '{...attrs(' in tag and '"aria-label": example.title' in text, tag


def test_the_playground_shows_code_and_a_chart_before_python():
    # /playground stayed blank for the ten seconds or so that Python takes to start.
    page = (DOCS / 'components' / 'playground' / 'Page.astro').read_text(encoding='utf-8')
    assert re.search(r'slot="fallback".*\{example\.code\}', page, re.S)
    for path in ('playground.astro', 'examples/[id].astro'):
        assert '<PlaygroundPage example={' in (DOCS / 'src' / 'pages' / path).read_text(encoding='utf-8'), path


def test_an_example_file_shows_the_lines_after_its_marker_and_runs_whole(tmp_path):
    import examples
    path = tmp_path / 'demo.py'
    path.write_text('# title: Demo\n# data: none\nimport pandas as pd\n# ---\npd.DataFrame({"a": [1]})\n',
                    encoding='utf-8')
    parsed = examples.parse(path)
    assert parsed['title'] == 'Demo' and parsed['partial']
    assert parsed['shown'] == 'pd.DataFrame({"a": [1]})'
    assert parsed['code'] == 'import pandas as pd\npd.DataFrame({"a": [1]})\n'



def prose(path) -> str:
    """A guide's words: no front matter, code, components or link targets."""
    text = re.sub(r'\A---.*?---', '', path.read_text(encoding='utf-8'), flags=re.S)
    text = re.sub(r'```.*?```|`[^`]*`|<[^>]+>|\]\([^)]*\)', ' ', text, flags=re.S)
    return text


WORDS_ABOUT_OURSELVES = re.compile(
    r"\b(designed|beautiful|powerful|seamless(?:ly)?|effortless(?:ly)?|simply|just|learn more|let's"
    r"|congratulations)\b", re.I)


@pytest.mark.parametrize('path', GUIDES, ids=lambda p: p.stem)
def test_guides_say_what_happens_not_how_good_it_is(path):
    # AGENTS.md "The docs site": no words about ourselves; descriptions are outcomes too, so front matter counts.
    text = path.read_text(encoding='utf-8')
    found = WORDS_ABOUT_OURSELVES.findall(re.sub(r'```.*?```|`[^`]*`', ' ', text, flags=re.S))
    assert not found, f'{path.name}: {found}'


@pytest.mark.parametrize('path', GUIDES, ids=lambda p: p.stem)
def test_guides_stay_within_their_length(path):
    # docs/REWRITE.md §7.5: past about 1,500 words of prose, split the guide by job.
    words = len(re.findall(r"[A-Za-z][A-Za-z'-]*", prose(path)))
    assert words <= 1500, f'{path.name}: {words} words'


def test_a_block_keeps_the_html_it_displays_once(tmp_path):
    page = tmp_path / 'page.mdx'
    page.write_text('---\ntitle: A\n---\n```python run\nfrom notecharts import browse_palettes\nbrowse_palettes("Teal")\n```\n'
                    '```python run\n1 + 1\n```\n', encoding='utf-8')
    with snippets.quiet_exports():
        swatches, number = snippets.run_page(page).values()
    assert swatches['html'].count('class="nc-palettes"') == 1  # the check that a block runs alone runs it too
    assert 'html' not in number and number['output'] == '2'


def test_every_code_block_has_the_wrap_and_copy_buttons():
    # Astro's own <Code> has neither; adapters/fumapress/Code.astro puts it in our block.
    for path in (DOCS / 'src').rglob('*.astro'):
        assert 'astro:components' not in path.read_text(encoding='utf-8'), path.name


def test_a_page_can_show_one_chart_twice():
    # Two copies had one element id, so the second drew over the first and left its own place empty.
    text = (DOCS / 'public' / 'nc' / 'charts.js').read_text(encoding='utf-8')
    assert '`${config.id}-${++drawings}`' in text


def test_the_features_page_shows_what_was_measured():
    # Its code runs by hand (scripts/compare_libraries.py), so a missing picture or size would only show on the page.
    import json
    compare = DOCS / 'compare'
    measured = json.loads((compare / 'measured.json').read_text(encoding='utf-8'))
    others = {p.stem for p in compare.glob('*.py')}
    for found in (measured['versions'], measured['small'], measured['large']):
        assert set(found) == others | {'notecharts'}
    assert {p.stem for p in (DOCS / 'public' / 'compare').iterdir()} == others


def test_scripts_a_page_imports_for_their_effects_survive_the_build():
    # package.json's sideEffects lists the files that do something when imported. The landing page's wasn't there, so
    # the deployed page had no script at all, while the dev server, which drops nothing, showed it working.
    import json
    kept = {(DOCS / path).resolve() for path in json.loads((DOCS / 'package.json').read_text(encoding='utf-8'))['sideEffects']}
    for page in [*(DOCS / 'src').rglob('*.astro'), *(DOCS / 'components').rglob('*.astro')]:
        for script in re.findall(r'<script>(.*?)</script>', page.read_text(encoding='utf-8'), re.S):
            for path in re.findall(r'^\s*import "(\.[^"]+)"', script, re.M):
                assert (page.parent / f'{path}.ts').resolve() in kept, f'{page.name}: {path}'


def test_the_landing_page_offers_every_template_and_look():
    from notecharts import templates
    from notecharts.themes import THEMES
    page = (DOCS / 'src' / 'pages' / 'index.astro').read_text(encoding='utf-8')
    looks = re.search(r'const looks = \[(.*?)\]', page)[1]
    assert set(re.findall(r'"([\w-]+)"', looks)) == set(THEMES)
    charts = (DOCS / 'components' / 'landing' / 'charts.ts').read_text(encoding='utf-8')
    drawn = re.findall(r'\{ name: "(\w+)", id: "([\w-]+)" \}', charts)
    assert {name for name, _ in drawn} == {name for name in vars(templates) if name in notecharts.__all__}
    for name, id in drawn:  # the page shows an example's last lines as the call that draws it
        assert (DOCS / 'examples' / f'{id}.py').read_text(encoding='utf-8').rstrip().split('\n\n')[-1].startswith(f'{name}('), id


def test_zooming_the_stars_keeps_the_plot_in_place():
    # ECharts, fitting margins to a flipped axis' labels, squashed the plot to a quarter of its height at some zooms.
    code = (DOCS / 'examples' / 'landing-stars.py').read_text(encoding='utf-8')
    assert '"outerBoundsMode": "none"' in code


def test_only_the_pointer_colours_a_piece_of_the_art():
    works = (DOCS / 'components' / 'landing' / 'works.ts').read_text(encoding='utf-8')
    calls = re.findall(r'pieces(?:: | = )(?:shell|rows)\((\w+),', works)
    assert len(calls) == 5 and not set(calls) - {'white', 'teal', 'blue'}


def test_the_landing_pages_sizes_are_the_ones_measured():
    import json
    measured = json.loads((DOCS / 'compare' / 'measured.json').read_text(encoding='utf-8'))['large']
    code = (DOCS / 'examples' / 'landing-sizes.py').read_text(encoding='utf-8')
    names = re.findall(r'"([\w ]+)"', re.search(r'"library": \[(.*?)\]', code)[1])
    sizes = [float(n) for n in re.search(r'"MB": \[(.*?)\]', code)[1].split(',')]
    assert sizes == [round(measured[name.lower()] / 1e6, 1) for name in names]
