"""Write the API reference as MDX pages, from the docstrings and signatures.

The docstrings are the reference: each page renders one verbatim, as Markdown,
so the site carries everything help() shows and adds to it, never restates it.
A file in reference-extra/<slug>.mdx is appended to its page: notes and
examples that belong on the site only.
"""

import ast
import inspect
import json
import re
import sys
import typing
from pathlib import Path

import notecharts
from notecharts.chart import Image, Video

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from sync_docstrings import entries, sections  # noqa: E402  one parser decides what a docstring means

DOCS = Path(__file__).parents[1]
OUT = DOCS / 'content' / 'docs' / 'reference'
EXTRA = DOCS / 'reference-extra'
SOURCE = 'https://github.com/dmunish/notecharts/blob/main/'
# The released site, from astro.config.mjs: docstrings link to its guides by full URL, in every version built.
SITE = ''.join(re.search(pattern, (DOCS / 'astro.config.mjs').read_text(encoding='utf-8'), re.M)[1]
               for pattern in (r'^  site: "(.*)",$', r'DOCS_BASE \?\? "(.*)"'))
GUIDES = DOCS / 'content' / 'docs'

# The sidebar: (separator, [(name, object)]). Methods are named Class.method.
NOT_RUN = {'install_browser', 'Chart.show'}  # one downloads 120 MB, the other opens a browser
CHART_METHODS = ['show', 'with_options', 'to_html', 'to_image', 'to_video', 'save', 'to_python', 'to_js', 'widget']
GROUPS = [
    ('Chart', ['Chart', *(f'Chart.{m}' for m in CHART_METHODS)]),
    ('Templates', ['bar', 'line', 'scatter', 'histogram', 'boxplot', 'heatmap', 'pie', 'radar']),
    ('Looks and colour', ['theme', 'set_defaults', 'palette', 'gradient', 'browse_palettes']),
    ('Code', ['from_js', 'JS']),
    ('Files', ['install_browser', 'Image', 'Video']),
    ('Types', ['Option', 'OptionWarning', 'ChartWidget']),
]


def resolve(name: str):
    if name == 'Image':
        return Image
    if name == 'Video':
        return Video
    if name == 'ChartWidget':
        from notecharts.widget import ChartWidget
        return ChartWidget
    obj = notecharts
    for part in name.split('.'):
        obj = getattr(obj, part)
    return obj


def slug(name: str) -> str:
    return name.lower().replace('.', '-').replace('_', '-')  # capitals add no hyphen: Chart.widget isn't ChartWidget


NAMES = [name for _, names in GROUPS for name in names]
LINKS = {name.split('.')[-1] if name.startswith('Chart.') else name: f'/docs/reference/{slug(name)}' for name in NAMES}
LINKS |= {name: f'/docs/reference/{slug(name)}' for name in NAMES}


# ── Text ──────────────────────────────────────────────────────────────────

ESCAPE = re.compile(r'([\\`*_{}\[\]<>|#~])')
TOKENS = re.compile(r'''
    (?P<url>https?://[^\s)]+[^\s).,;:])
  | (?P<call>[A-Za-z_][\w.]*\([^()\n]*\))
  | (?P<kw>[a-z_]\w*=(?:True|False|None|-?\d[\d.]*|"[^"\n]*")?)(?=[\s,.;:)]|$)
  | (?P<str>"[^"\n]{1,60}")
  | (?P<attr>[A-Za-z_]\w+\.[A-Za-z_]\w+(?:\.\w+)*)
''', re.X)
OPEN = {'{': '}', '[': ']', '(': ')'}


def literal_end(text: str, i: int) -> int:
    """The end of a bracketed Python literal starting at *i*, such as {"a": 1} or (None, "x"); or -1."""
    if text[i] not in OPEN:
        return -1
    depth, quote = 0, False
    for j in range(i, min(len(text), i + 200)):
        c = text[j]
        if c == '"':
            quote = not quote
        elif not quote and c in OPEN:
            depth += 1
        elif not quote and c in OPEN.values():
            depth -= 1
            if depth == 0:
                segment = text[i:j + 1]
                try:
                    ast.literal_eval(segment)
                except (ValueError, SyntaxError):
                    return -1
                return j + 1 if '"' in segment else -1
    return -1


def heading_id(heading: str) -> str:
    """The anchor Fumadocs gives a heading."""
    return re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')


def guide(url: str) -> tuple[str, str] | None:
    """A link to one of the site's guides as (its title, and section if any; its path on the site), or None."""
    if not url.startswith(SITE + '/docs/'):
        return None
    path = url[len(SITE):]
    page, _, anchor = path.removeprefix('/docs/').partition('#')
    text = (GUIDES / f'{page or "index"}.mdx').read_text(encoding='utf-8')
    title = re.search(r'^title: (.*)$', text, re.M)[1]
    if anchor:
        title += ': ' + next(h for h in re.findall(r'^#+ (.*)$', text, re.M) if heading_id(h) == anchor)
    return title, path


def code(text: str) -> str:
    fence = '``' if '`' in text else '`'
    return f'{fence}{text}{fence}'


def inline(text: str) -> str:
    """Plain docstring text as MDX: escaped, with code, calls and links marked."""
    out, i = [], 0
    while i < len(text):
        word_start = i == 0 or not (text[i - 1].isalnum() or text[i - 1] in '_.')
        if (end := literal_end(text, i)) > 0:
            out.append(code(text[i:end]))
            i = end
            continue
        match = TOKENS.match(text, i) if word_start or text[i] in '"h' else None
        if match:
            kind, value = match.lastgroup, match.group()
            if kind == 'url' and (link := guide(value)):
                out.append('[' + ESCAPE.sub(r'\\\1', link[0]) + f']({link[1]})')
            elif kind == 'url':
                out.append('[' + ESCAPE.sub(r'\\\1', value) + f']({value})')
            elif kind == 'call' and (name := value.split('(')[0]) in LINKS and value.endswith('()'):
                out.append(f'[{code(value)}]({LINKS[name]})')
            else:
                out.append(code(value))
            i = match.end()
            continue
        out.append(ESCAPE.sub(r'\\\1', text[i]))
        i += 1
    return ''.join(out)


def body(lines: list[str]) -> str:
    """Docstring lines (dedented) as Markdown: paragraphs, "- " lists, fenced code."""
    blocks, block = [], []
    for line in lines + ['']:
        if line.strip():
            block.append(line)
        elif block:
            blocks.append(block)
            block = []
    out = []
    for block in blocks:
        if block[0].startswith('```'):
            out.append('\n'.join(block))
            continue
        items: list[tuple[int, list[str]]] = []   # (indent, text) per list item; -1 is a paragraph
        for line in block:
            indent = len(line) - len(line.lstrip())
            stripped = line.strip()
            if stripped.startswith('- '):
                items.append((indent, [stripped[2:]]))
            elif items and items[-1][0] >= 0 and indent > items[-1][0]:
                items[-1][1].append(stripped)
            elif items and items[-1][0] < 0:
                items[-1][1].append(stripped)
            else:
                items.append((-1, [stripped]))
        parts, levels = [], []
        for indent, text in items:
            joined = inline(' '.join(text))
            if indent < 0:
                parts.append(('\n' if parts else '') + joined + '\n')
                levels = []
                continue
            while levels and levels[-1] > indent:
                levels.pop()
            if not levels or levels[-1] < indent:
                levels.append(indent)
            parts.append('  ' * (len(levels) - 1) + '- ' + joined)
        out.append('\n'.join(p.rstrip('\n') for p in parts))
    return '\n\n'.join(out)


def dedent_entry(lines: list[str]) -> tuple[str, list[str]]:
    """An Args-style entry's name and its description lines, dedented."""
    first = lines[0].strip()
    name, _, text = first.partition(': ')
    return name, [text] + [line[8:] if line.startswith('        ') else line.strip() for line in lines[1:]]


# ── Signatures ────────────────────────────────────────────────────────────

def annotation(tp) -> str:
    if tp is inspect.Parameter.empty:
        return ''
    if isinstance(tp, str):
        return tp
    if tp is type(None):
        return 'None'
    if isinstance(tp, list):  # a Callable's arguments
        return f'[{", ".join(map(annotation, tp))}]'
    if getattr(tp, '__name__', None) == 'PaletteName' or type(tp).__name__ == 'TypeAliasType':
        return tp.__name__
    origin, args = typing.get_origin(tp), typing.get_args(tp)
    if origin is typing.Literal:
        return ' | '.join(repr(a).replace("'", '"') for a in args)
    if origin in (typing.Union, getattr(__import__('types'), 'UnionType', None)):
        return ' | '.join(annotation(a) for a in args)
    if origin is not None:
        name = getattr(origin, '__name__', str(origin))
        return f'{name}[{", ".join(annotation(a) for a in args)}]' if args else name
    name = getattr(tp, '__name__', None) or str(tp)
    return {'Any': 'Any'}.get(name, name).replace('typing.', '')


def signature(name: str, obj) -> str:
    """The call as Python, one parameter a line when it doesn't fit on one."""
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return ''
    params, star = [], False
    for p in sig.parameters.values():
        if p.name == 'self':
            continue
        if p.kind is p.KEYWORD_ONLY and not star:
            params.append('*')
            star = True
        if p.kind is p.VAR_POSITIONAL:
            star = True
        text = ('*' if p.kind is p.VAR_POSITIONAL else '**' if p.kind is p.VAR_KEYWORD else '') + p.name
        if (a := annotation(p.annotation)) and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            text += f': {a}'
        if p.default is not p.empty:
            text += f' = {p.default!r}'.replace("'", '"') if a else f'={p.default!r}'.replace("'", '"')
        params.append(text)
        if p.kind is p.POSITIONAL_ONLY and (p is list(sig.parameters.values())[-1] or
                                            list(sig.parameters.values())[list(sig.parameters).index(p.name) + 1].kind
                                            is not p.POSITIONAL_ONLY):
            params.append('/')
    call = name if not name.startswith('Chart.') else 'chart.' + name.split('.', 1)[1]
    if inspect.isclass(obj) and name not in ('Chart', 'JS'):
        call = name
    ret = annotation(sig.return_annotation)
    ret = f' -> {ret.split(".")[-1]}' if ret and ret != 'None' else ''
    one = f'{call}({", ".join(params)}){ret}'
    if len(one) <= 72:
        return one
    return f'{call}(\n' + ''.join(f'    {p},\n' for p in params) + f'){ret}'


def defaults(obj) -> dict[str, tuple[str, str]]:
    """Each parameter's annotation and default, as text."""
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return {}
    return {p.name: (annotation(p.annotation), '' if p.default is p.empty else repr(p.default).replace("'", '"'))
            for p in sig.parameters.values()}


# ── Examples ──────────────────────────────────────────────────────────────

def examples(lines: list[str]) -> str:
    """The Examples section: prose between runnable fences, one fence per shown result."""
    out, prose, pending, statement = [], [], [], []

    def flush_prose():
        if prose:
            out.append(body(prose))
            prose.clear()

    def end_statement():
        if not statement:
            return
        text = '\n'.join(statement)
        statement.clear()
        pending.append(text)
        try:
            node = ast.parse(text).body[-1]
        except SyntaxError:
            return
        if isinstance(node, ast.Expr):
            out.append('```python run\n' + '\n'.join(pending) + '\n```')
            pending.clear()

    output: list[str] = []
    for raw in lines + ['']:
        line = raw[4:] if raw.startswith('    ') else raw.strip()
        if line.startswith('>>> '):
            end_statement()
            flush_prose()
            statement.append(line[4:])
        elif line.startswith('... '):
            statement.append(line[4:])
        elif line == '...':
            statement.append('')
        elif statement and line.strip():
            output.append(line)
        else:
            end_statement()
            if pending:
                out.append('```python run\n' + '\n'.join(pending) + '\n```')
                pending.clear()
            if output:
                out.append('```text\n' + '\n'.join(output) + '\n```')
                output.clear()
            prose.append(line)
    flush_prose()
    return '\n\n'.join(part for part in out if part.strip())


# ── Pages ─────────────────────────────────────────────────────────────────

STYLE = ('title', 'theme', 'palette', 'width', 'height', 'options')  # the keywords every template ends with


def chips(text: str) -> str:
    """The Examples section as <Chip>s, one per caption (the prose before an example), which names it. Results
    under one caption share a chip; the first examples have none and are the basic ones."""
    found: list[tuple[list[str], list[str]]] = []
    for part in text.split('\n\n'):
        if part.startswith('```text') and '```python run' in text:
            continue  # the page shows what the run printed
        if not part.startswith('```'):
            if not found or found[-1][1]:
                found.append(([], []))
            found[-1][0].append(part)
        else:
            if not found:
                found.append(([], []))
            found[-1][1].append(part)
    out = []
    for caption, parts in (f for f in found if f[1]):
        text = re.sub(r'[`:]', '', ' '.join(caption)).strip()
        label = text.split(',')[0] or 'Basic'
        # A caption its label already says in full isn't said twice.
        out += [f'<Chip label={{{json.dumps(label, ensure_ascii=False)}}}>', '',
                *(p + '\n' for p in (caption if text != label else []) + parts), '</Chip>', '']
    return '\n'.join(['<Chips>', '', *out, '</Chips>'])


def param(name: str, desc: list[str], tp: str = '', default: str = '', anchor: bool = True) -> list[str]:
    """One row. Its name is a heading, for the table of contents, unless the page has that anchor already."""
    attrs = '' if anchor else f' name={json.dumps(name)}'
    attrs += (f' type={{{json.dumps(tp)}}}' if tp else '') + (f' default={{{json.dumps(default)}}}' if default else '')
    return [f'<Param{attrs}>', '', *([f'### {inline(name)}', ''] if anchor else []),
            body(desc), '', '</Param>', '']


def doc_of(name: str, obj) -> str:
    """The docstring help() shows; Option's lives in its stub, since at runtime it is dict."""
    if name != 'Option':
        return inspect.getdoc(obj) or ''
    stub = (ROOT / 'notecharts' / 'option.pyi').read_text(encoding='utf-8')
    text = re.search(r'^class Option\(.*?\n    """(.*?)"""', stub, re.S | re.M)[1]
    return inspect.cleandoc(text)


def summary_of(doc: str) -> str:
    return doc.split('\n', 1)[0].strip()


def page(name: str) -> str:
    obj = resolve(name)
    doc = doc_of(name, obj)
    parts = sections(doc)
    intro = parts[''][1:]
    kind = 'class' if inspect.isclass(obj) else 'method' if '.' in name else 'function'
    title = name if kind == 'class' and name != 'Chart' else f'{name}()'
    lines = [
        '---',
        f'title: {json.dumps(title)}',
        f'description: {json.dumps(summary_of(doc))}',
        'reference: true',
        '---',
        '',
        '{/* Generated from the docstring by docs/tooling/reference.py. Edit the docstring, not this file. */}',
        '',
    ]
    if 'Examples' in parts:
        shown = examples(parts['Examples'])
        lines += [chips(shown.replace('```python run', '```python') if name in NOT_RUN else shown), '']
    if name != 'Option' and (sig := signature(name, obj)):
        source = inspect.getsourcefile(inspect.unwrap(obj))
        line = inspect.getsourcelines(obj)[1]
        where = Path(source).resolve().relative_to(ROOT).as_posix()
        lines += [f'<Signature kind="{kind}" source="{SOURCE}{where}#L{line}">', '',
                  f'```python\n{sig}\n```', '', '</Signature>', '']
    if text := body(intro).strip():
        lines += [text, '']
    if 'Args' in parts:
        types = defaults(obj)
        args = entries(parts['Args'])
        shared = [a for a in args if a in STYLE] if sum(a in STYLE for a in args) >= 5 else []
        for heading, names in (('Parameters', [a for a in args if a not in shared]), ('Style keywords', shared)):
            if names:
                lines += [f'## {heading}', '', *(['Every template takes these six.', ''] if names is shared else []),
                          '<Params>', '']
                for arg in names:
                    lines += param(arg, dedent_entry(args[arg])[1], *types.get(arg, ('', '')))
                lines += ['</Params>', '']
    for section, heading in (('Attributes', 'Attributes'), ('Returns', 'Returns'), ('Raises', 'Raises')):
        if section not in parts:
            continue
        lines += [f'## {heading}', '']
        content = parts[section]
        if section in ('Raises', 'Attributes'):
            lines += ['<Params>', '']
            for entry in entries(content).values():
                key, desc = dedent_entry(entry)
                lines += param(key, desc, anchor=section == 'Attributes' and 'Args' not in parts)
            lines += ['</Params>', '']
        else:
            lines += [body([line[4:] if line.startswith('    ') else line.strip() for line in content]), '']
    if inspect.isclass(obj) and name not in ('Chart', 'Option'):
        for method, f in vars(obj).items():
            if method.startswith('_') or not inspect.isfunction(f) or not f.__doc__:
                continue
            mdoc = sections(inspect.getdoc(f))
            lines += [f'## {method}()', '', f'```python\n{signature(f"{name.lower()}.{method}", f)}\n```', '',
                      body(mdoc['']), '', '<Params>', '']
            for arg, entry in entries(mdoc['Args']).items():
                lines += param(arg, dedent_entry(entry)[1], *defaults(f)[arg], anchor=False)
            lines += ['</Params>', '', examples(mdoc['Examples']).replace('```python run', '```python'), '']
    if 'See Also' in parts:
        lines += ['## See also', '', '<Cards>', '']
        for other, entry in entries(parts['See Also']).items():
            _, desc = dedent_entry(entry)
            lines += [f'<Card title={json.dumps(other)} href="{LINKS[other]}">', '', inline(' '.join(desc)), '', '</Card>', '']
        lines += ['</Cards>', '']
    if (extra := EXTRA / f'{slug(name)}.mdx').exists():
        lines += [extra.read_text(encoding='utf-8')]
    return '\n'.join(lines).rstrip() + '\n'


def write() -> list[Path]:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob('*.mdx'):
        old.unlink()
    written = []
    for name in NAMES:
        path = OUT / f'{slug(name)}.mdx'
        path.write_text(page(name), encoding='utf-8', newline='\n')
        written.append(path)
    pages = ['index']
    for group, names in GROUPS:
        pages += [f'---{group}---', *(slug(n) for n in names)]
    (OUT / 'meta.json').write_text(json.dumps({'title': 'Reference', 'root': True, 'pages': pages}, indent=2) + '\n',
                                   encoding='utf-8')
    rows = '\n'.join(
        f'| [`{n if inspect.isclass(resolve(n)) and n != "Chart" else n + "()"}`]({LINKS[n]}) | '
        f'{inline(summary_of(doc_of(n, resolve(n))))} |'
        for _, names in GROUPS for n in names)
    (OUT / 'index.mdx').write_text(
        '---\ntitle: Reference\ndescription: Every public function and class, from its docstring.\n---\n\n'
        'Each page here is the docstring that help() and Shift-Tab show, with live examples. '
        'The guides explain when to reach for each one.\n\n'
        '| Name | What it does |\n|---|---|\n' + rows + '\n', encoding='utf-8', newline='\n')
    return written


if __name__ == '__main__':
    print(f'{len(write())} reference pages')
