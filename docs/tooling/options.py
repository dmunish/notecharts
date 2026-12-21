"""Write the options reference: ECharts' option docs as Python, one page per component and series type.

    generated: content/docs/options-reference/<page>.mdx (a heading and <OptionTree id=...>) and
    generated/options/<page>.json (the tree the component draws), from the option.json that
    scripts/generate_option.py reads, at the ECharts version pinned in notecharts/_assets.py.

The text is ECharts' own, shortened to its first paragraph: the docs are Apache-2.0, adapted here with that
said on every page. A key's page on echarts.apache.org is one link away for the rest.
"""

import json
import re
import sys
from pathlib import Path

import notecharts._assets as assets

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import generate_option as source  # noqa: E402  the one reader of option.json

DOCS = Path(__file__).parents[1]
PAGES = DOCS / 'content' / 'docs' / 'options-reference'
TREES = DOCS / 'generated' / 'options'
ECHARTS = 'https://echarts.apache.org/en/'
NOTICE = ('Adapted from the [Apache ECharts documentation](https://echarts.apache.org/en/option.html), '
          'licensed under the Apache License 2.0. Apache ECharts is a trademark of the Apache Software '
          'Foundation, which does not endorse notecharts.')


def kebab(key: str) -> str:
    return re.sub(r'(?<=[a-z])([A-Z]|\d+[A-Z]?)', r'-\1', key).lower()


def text(node: dict) -> str:
    """The node's first paragraph, as plain text, without the stub's escaping or its default line."""
    return source.doc({**node, 'default': None}).replace('\\\\', '\\').replace('\\"\\"\\"', '"""')


def entry(key: str, node: dict, anchor: str, page: str) -> dict:
    """A key's row: its types, default, description and children."""
    kinds = node.get('type') or []
    kinds = [kinds] if isinstance(kinds, str) else list(kinds)
    out: dict = {'k': key, 't': kinds}
    if node.get('default') not in (None, ''):
        value = node['default']
        out['d'] = value if isinstance(value, str) else json.dumps(value)
    if description := text(node):
        out['p'] = description
    if (node.get('uiControl') or {}).get('type') == 'enum':
        out['e'] = [o.strip() for o in node['uiControl'].get('options', '').split(',') if o.strip()]
    items = node.get('items')
    props = node.get('properties') or {}
    if isinstance(items, dict) and not props:
        if 'anyOf' in items:
            out['v'] = [{'kind': source.discriminator(member), 'c': children(member, f'{anchor}-{source.discriminator(member)}', page)}
                        for member in items['anyOf'] if member.get('properties')]
        elif items.get('properties'):
            out['a'] = 1  # a list of these
            props = items['properties']
    if props:
        out['c'] = children({'properties': props}, anchor, page)
    return out


def children(node: dict, anchor: str, page: str) -> list[dict]:
    return [entry(key, child, f'{anchor}.{key}', page) for key, child in (node.get('properties') or {}).items()]


def pages() -> dict[str, dict]:
    """Page slug -> {title, kind, summary, tree}: a page per component, and one per series type."""
    found, single = {}, []
    for key, node in source.merged_option().items():
        page = node['page']
        if key == 'series':
            for member in node['items']['anyOf']:
                kind = source.discriminator(member)
                if kind and member.get('properties'):
                    found[f'series-{kebab(kind)}'] = {
                        'title': f'series-{kind}', 'group': 'Series', 'summary': text(member),
                        'tree': children(member, f'series-{kind}', member['page']), 'kind': kind, 'doc': member['page']}
            continue
        tree = entry(key, node, key, page)
        if not (node.get('properties') or isinstance(node.get('items'), dict)):
            single.append(tree)  # a key with nothing under it joins the rest, on one page
            continue
        found[kebab(key)] = {'title': key, 'group': 'Components', 'summary': text(node), 'tree': [tree], 'kind': None, 'doc': page}
    found = {'global': {'title': 'Global options', 'group': 'Components', 'kind': None, 'tree': single, 'doc': 'option.html',
                        'summary': 'Options that sit at the top of the options dict: colours, animation and more.'}} | found
    return found


def mdx(slug: str, page: dict) -> str:
    title = page['title']
    first = page['summary'].split('\n')[0]
    path = (f'"series": [{{"type": "{page["kind"]}", ...}}]' if page['kind']
            else '...' if title == 'Global options' else f'"{title}": {{...}}')
    series = f' series="{page["kind"]}"' if page['kind'] else ''
    return f'''---
title: {json.dumps(title)}
description: {json.dumps(first)}
---

{{/* Generated from ECharts' option docs by docs/tooling/options.py. */}}

In a chart's options, as Python: `{{{path}}}`.

<OptionTree id="{slug}"{series} />

{NOTICE}
'''


def write() -> int:
    found = pages()
    for folder in (PAGES, TREES):
        folder.mkdir(parents=True, exist_ok=True)
        for old in list(folder.glob('*.mdx')) + list(folder.glob('*.json')):
            old.unlink()
    for slug, page in found.items():
        (PAGES / f'{slug}.mdx').write_text(mdx(slug, page), encoding='utf-8', newline='\n')
        tree = {'doc': page['doc'], 'rows': page['tree']}  # doc: the ECharts page the keys' anchors are on
        (TREES / f'{slug}.json').write_text(json.dumps(tree, separators=(',', ':')), encoding='utf-8')
    groups: dict[str, list[str]] = {}
    for slug, page in found.items():
        groups.setdefault(page['group'], []).append(slug)
    index = [f'---\ntitle: Options reference\ndescription: Every ECharts option as a Python dict key, from the ECharts {assets.LIBRARIES["echarts"].split("@")[1].split("/")[0]} docs.\n---\n',
             "An option's path in Python is the nesting of its keys: the ECharts docs' `series.bar.label.position` is "
             '`{"series": [{"type": "bar", "label": {"position": ...}}]}`. Open a key to read what it is and where it sits.', '',
             'A key can be a function where it says so: pass it as [`JS()`](/docs/reference/js). To see a template\'s options, print them with [`to_python()`](/docs/reference/chart-to-python).', '']
    for group, slugs in groups.items():
        index += [f'## {group}', '', *[f'- [`{found[s]["title"]}`](/docs/options-reference/{s})' for s in slugs], '']
    index += [NOTICE, '']
    (PAGES / 'index.mdx').write_text('\n'.join(index), encoding='utf-8', newline='\n')
    sidebar = ['index']
    for group, slugs in groups.items():
        sidebar += [f'---{group}---', *slugs]
    (PAGES / 'meta.json').write_text(json.dumps({'title': 'Options', 'root': True, 'pages': sidebar}, indent=2) + '\n', encoding='utf-8')
    return len(found)
