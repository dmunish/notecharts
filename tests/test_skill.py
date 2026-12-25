"""The agent skill teaches by example, so its examples must run, render, link correctly and follow its own rules."""

import ast
import os
import re
from pathlib import Path

import pytest

from notecharts import Chart
from notecharts import chart as chart_module

from test_export import has_browser

SKILL = Path(__file__).parents[1] / 'skills' / 'notecharts'
PAGES = sorted(SKILL.rglob('*.md'))
BLOCK = re.compile(r'^```(\w*)\n(.*?)^```', re.S | re.M)


def blocks(page: Path, language: str = 'python') -> list[tuple[int, str]]:
    text = page.read_text(encoding='utf-8')
    return [(text.count('\n', 0, m.start()) + 2, m[2]) for m in BLOCK.finditer(text) if m[1] == language]


def slug(heading: str) -> str:
    """GitHub's anchor for a heading."""
    return re.sub(r'[^\w\- ]', '', heading.strip().lower()).replace(' ', '-')


def anchors(page: Path) -> set[str]:
    text = BLOCK.sub('', page.read_text(encoding='utf-8'))
    return {slug(h) for h in re.findall(r'^#+ (.*)$', text, re.M)}


@pytest.mark.parametrize('page', PAGES, ids=lambda p: p.name)
def test_links_point_at_real_files_and_headings(page):
    text = re.sub(r'`[^`\n]*`', '', BLOCK.sub('', page.read_text(encoding='utf-8')))  # code isn't a link
    broken = []
    for target in re.findall(r'\]\(([^)\s]+)\)', text):
        if target.startswith(('http://', 'https://')):
            continue
        path, _, anchor = target.partition('#')
        linked = (page.parent / path).resolve() if path else page
        if not linked.exists() or (anchor and anchor not in anchors(linked)):
            broken.append(target)
    assert not broken


@pytest.mark.parametrize('page', [p for p in PAGES if blocks(p)], ids=lambda p: p.name)
@pytest.mark.slow
def test_examples_run_and_render(page, tmp_path, monkeypatch):
    """Each page's blocks run in order in one namespace, like notebook cells, and every chart a
    cell shows is rendered by a real browser. NOTECHARTS_SKILL_IMAGES=<folder> keeps the images."""
    import IPython.display

    browser = has_browser()
    if not browser:
        monkeypatch.setattr(chart_module, 'render_image', lambda page: b'')
    shown: list[tuple[int, Chart]] = []
    line = 0
    monkeypatch.setattr(IPython.display, 'display', lambda *objs, **kw: shown.extend(
        (line, o) for o in objs if isinstance(o, Chart)) or IPython.display.DisplayHandle())
    monkeypatch.setattr(Chart, 'show', lambda self: shown.append((line, self)))
    monkeypatch.chdir(tmp_path)
    namespace: dict = {}
    for line, code in blocks(page):
        tree = ast.parse(code)
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        exec(compile(tree, f'{page.name}:{line}', 'exec'), namespace)
        if last is not None:
            value = eval(compile(ast.Expression(last.value), f'{page.name}:{line}', 'eval'), namespace)
            shown += [(line, c) for c in (value if isinstance(value, list) else [value]) if isinstance(c, Chart)]
    keep = os.environ.get('NOTECHARTS_SKILL_IMAGES')
    for i, (line, chart) in enumerate(shown):
        if not chart.width.endswith('px'):  # a notebook cell is about 700 px wide
            chart = chart.with_options(width=700)
        image = chart.to_image('png')  # raises with the JavaScript error if ECharts rejects the options
        if keep and browser:
            Path(keep).mkdir(parents=True, exist_ok=True)
            (Path(keep) / f'{page.stem}-{line:04d}-{i}.png').write_bytes(image)


def shown_code(page: Path) -> list[tuple[int, str]]:
    """Each example as an agent would copy it: the deliberate "Not this" code and comment lines removed."""
    found = []
    for line, code in blocks(page):
        kept, skipping = [], False
        for text in code.splitlines():
            if text.lstrip().startswith('# Not this'):
                skipping = True
            elif text.lstrip().startswith('# But this'):
                skipping = False
            if not skipping and not text.lstrip().startswith('#'):
                kept.append(text)
        found.append((line, '\n'.join(kept)))
    return found


RED, GREEN = re.compile(r"#(e15759|d62728|ff0000)\b|'red'|\"red\"", re.I), re.compile(r"#(59a14f|2ca02c|00ff00)\b|'green'|\"green\"", re.I)
RULES = {
    'smooth without "smoothMonotone": "x"': lambda code: '"smooth"' in code and '"smoothMonotone"' not in code,
    'symbolSize scaled linearly (a diameter): use a square root': lambda code: re.search(
        r'"inRange": \{[^}]*"symbolSize"|"symbolSize": JS\((?![^)]*sqrt)', code),
    'rotated axis labels': lambda code: re.search(r'"rotate": [1-9]', code),
    'text under 12 px': lambda code: any(int(size) < 12 for size in re.findall(r'"fontSize": (\d+)', code)),
    'red against green': lambda code: RED.search(code) and GREEN.search(code),
    'containLabel, deprecated in ECharts 6': lambda code: 'containLabel' in code,
    'aria.description instead of aria.label.description': lambda code: re.search(r'"aria": \{[^}]*"description"', code),
}


@pytest.mark.parametrize('page', [p for p in PAGES if blocks(p)], ids=lambda p: p.name)
def test_examples_follow_the_rules(page):
    broken = [f'{page.name}:{line}: {rule}' for line, code in shown_code(page)
              for rule, breaks in RULES.items() if breaks(code)]
    assert not broken


def test_patterns_take_colours_from_the_look():
    # Patterns claim to work in any look, light or dark, so colours come from the roles in Setup.
    setup, *examples = shown_code(SKILL / 'references' / 'patterns.md')
    assert not [f'patterns.md:{line}' for line, code in examples if re.search(r'["\']#[0-9a-f]{3,8}["\']', code, re.I)]


def test_evals_are_well_formed():
    import json
    evals = json.loads((SKILL / 'evals' / 'evals.json').read_text(encoding='utf-8'))['evals']
    assert len(evals) >= 3 and all(e['prompt'] and e['expectations'] for e in evals)
