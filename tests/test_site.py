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
import sync_docstrings  # noqa: E402  (on the path through reference)

GUIDES = [p for p in (DOCS / 'content' / 'docs').rglob('*.mdx') if 'reference' not in p.parts]


def test_every_public_name_and_method_has_a_page():
    assert set(notecharts.__all__) <= set(reference.NAMES)
    methods = {m for m, f in vars(Chart).items() if not m.startswith('_') and inspect.isfunction(f)}
    assert methods <= set(reference.CHART_METHODS)


@pytest.mark.parametrize('name', reference.NAMES)
def test_each_page_carries_every_parameter_its_docstring_documents(name):
    obj = reference.resolve(name)
    args = sync_docstrings.sections(reference.doc_of(name, obj)).get('Args', [])
    page = reference.page(name)
    for param in sync_docstrings.entries(args):
        assert f'<Param name="{param}"' in page, param


def test_docstring_text_becomes_mdx():
    assert reference.inline('like bar() does') == 'like [`bar()`](/docs/reference/bar) does'
    assert reference.inline('works with group= and "light"') == 'works with `group=` and `"light"`'
    assert reference.inline('such as {"yAxis": {"name": "USD"}}.') == 'such as `{"yAxis": {"name": "USD"}}`.'
    assert reference.inline('a <div> and {braces}') == r'a \<div\> and \{braces\}'


def test_guides_link_only_to_reference_pages_that_exist():
    slugs = {reference.slug(name) for name in reference.NAMES} | {''}
    for path in GUIDES:
        for slug in re.findall(r'/docs/reference/?([\w-]*)', path.read_text(encoding='utf-8')):
            assert slug in slugs, f'{path.name}: /docs/reference/{slug}'


def test_guides_leave_parameters_to_the_reference():
    # A parameter's meaning lives in its docstring; a guide links to it instead of writing it again.
    for path in GUIDES:
        assert '<Param ' not in path.read_text(encoding='utf-8'), path.name
