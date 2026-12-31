"""Copy shared docstring entries from the docstring that owns each into the others that share it.

Editors and notebooks show a docstring as it is written, so every function carries the full text
of each parameter it takes. A parameter several functions share is written once, in its source
docstring below, and copied into the rest. Edit the source, then run this script; with --check it
only reports, and tests/test_docstrings.py fails while a copy differs.
"""

import ast
import inspect
import re
import sys
from pathlib import Path

import notecharts
from notecharts import templates

SECTIONS = ['Args', 'Returns', 'Raises', 'Attributes', 'Examples', 'See Also']
TEMPLATES = list(templates.__all__)
# (source, targets, parameters or whole sections)
SHARED = [
    ('Chart', TEMPLATES, ['width', 'height', 'theme']),
    ('bar', TEMPLATES, ['title', 'options', 'Returns']),
    ('bar', [t for t in TEMPLATES if t != 'heatmap'], ['palette']),
    ('bar', ['line', 'histogram', 'boxplot', 'pie'], ['data']),
    ('scatter', ['radar'], ['data']),
    ('bar', ['line', 'scatter'], ['group']),
    ('line', ['bar', 'scatter'], ['facet']),
    ('line', ['scatter', 'boxplot', 'pie'], ['Raises']),
    ('Chart.to_video', ['Chart.save'], ['fps', 'duration']),
    ('palette', ['gradient'], ['colors', 'reverse', 'lighten', 'saturate', 'alpha']),
]


def resolve(name: str):
    obj = notecharts
    for part in name.split('.'):
        obj = getattr(obj, part)
    return obj


def sections(doc: str) -> dict[str, list[str]]:
    """The docstring's lines by section; the text before the first one is under ''."""
    result, current = {'': []}, ''
    for line in doc.split('\n'):
        if line.endswith(':') and line[:-1] in SECTIONS:
            current = line[:-1]
            result[current] = []
        else:
            result[current].append(line)
    return result


def entries(lines: list[str]) -> dict[str, list[str]]:
    """A section's lines by what each entry names: a parameter, an error, or a "- " bullet's sibling."""
    result: dict[str, list[str]] = {}
    for line in lines:
        if match := re.match(r'    (?:- )?(\w[\w., ]*): ', line):
            result[match[1]] = []
        if result and line.strip():
            result[list(result)[-1]].append(line)
    return result


def spaced(args: dict[str, list[str]]) -> list[str]:
    """Entries as a section's lines, a blank one between them: without it, Pyright runs every parameter after
    a list together."""
    return [line for entry in args.values() for line in [*entry, '']]


def join(parts: dict[str, list[str]]) -> str:
    text = '\n'.join(parts[''])
    for name in SECTIONS:
        if name in parts:
            body = parts[name]
            while body and not body[-1].strip():
                body = body[:-1]
            text = text.rstrip('\n') + f'\n\n{name}:\n' + '\n'.join(body)
    return text


def synced(target: str, docs: dict[str, str]) -> str:
    """*target*'s docstring with every entry it shares copied from its source."""
    parts = sections(docs[target])
    for source, targets, names in SHARED:
        if target not in targets or source == target:
            continue
        theirs = sections(docs[source])
        for name in names:
            if name in SECTIONS:
                parts[name] = theirs[name]
                continue
            args = entries(parts['Args'])
            args[name] = entries(theirs['Args'])[name]
            order = [p for p in inspect.signature(resolve(target)).parameters if p in args]
            parts['Args'] = spaced({p: args[p] for p in order})
    return join(parts)


def docstring_nodes() -> dict[str, tuple[Path, ast.Expr]]:
    """Every source and target docstring's file and AST node."""
    names = {name for source, targets, _ in SHARED for name in [source, *targets]}
    nodes = {}
    for name in names:
        obj = resolve(name)
        path = Path(inspect.getsourcefile(inspect.unwrap(obj)))
        tree = ast.parse(path.read_text(encoding='utf-8'))
        node = tree
        for part in obj.__qualname__.split('.'):
            node = next(n for n in node.body if getattr(n, 'name', None) == part)
        nodes[name] = (path, node.body[0])
    return nodes


def main(check: bool) -> list[str]:
    """Write every copy, or with *check* only list the targets that differ."""
    nodes = docstring_nodes()
    docs = {name: inspect.cleandoc(node.value.value) for name, (_, node) in nodes.items()}
    stale = {name: text for name in docs if (text := synced(name, docs)) != docs[name]}
    if not check:
        edits: dict[Path, list[tuple[ast.Expr, str]]] = {}
        for name, text in stale.items():
            path, node = nodes[name]
            edits.setdefault(path, []).append((node, text))
        for path, changes in edits.items():
            lines = path.read_text(encoding='utf-8').split('\n')
            for node, text in sorted(changes, key=lambda c: -c[0].lineno):
                indent = ' ' * node.col_offset
                body = '\n'.join(indent + line if line else '' for line in text.split('\n'))
                lines[node.lineno - 1:node.end_lineno] = [f'{indent}"""{body[len(indent):]}\n{indent}"""']
            path.write_text('\n'.join(lines), encoding='utf-8', newline='\n')
    return sorted(stale)


if __name__ == '__main__':
    check = '--check' in sys.argv
    stale = main(check)
    if stale:
        print(('Out of date: ' if check else 'Updated: ') + ', '.join(stale))
    sys.exit(1 if check and stale else 0)
