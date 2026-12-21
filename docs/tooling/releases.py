"""Write the Releases page from the project's GitHub releases.

    generated: content/docs/releases.mdx, one section per release, newest first.

The release notes are written on GitHub, so they are read there and turned into MDX: braces and angle brackets
escaped, emoji dropped (the site has none). The last answer is kept in .cache/, so a build without the network
(or past GitHub's anonymous limit) still has the page.
"""

import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

DOCS = Path(__file__).parents[1]
OUT = DOCS / 'content' / 'docs' / 'releases.mdx'
CACHE = DOCS / '.cache' / 'releases.json'
REPOSITORY = 'dmunish/notecharts'
EMOJI = re.compile('[\u2600-\u27bf\u2b00-\u2bff\ufe0f\U0001f300-\U0001faff]\\s*')

HEAD = '''---
title: Releases
description: What changed in each version of notecharts, newest first.
---

Each section is a release on [GitHub]({url}). Upgrade with `pip install --upgrade notecharts`.

'''


def fetch() -> list[dict]:
    request = urllib.request.Request(f'https://api.github.com/repos/{REPOSITORY}/releases?per_page=100',
                                     headers={'Accept': 'application/vnd.github+json'})
    if token := os.environ.get('GITHUB_TOKEN'):
        request.add_header('Authorization', f'Bearer {token}')
    with urllib.request.urlopen(request, timeout=30) as response:
        releases = json.load(response)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(releases), encoding='utf-8')
    return releases


def releases() -> list[dict]:
    try:
        return fetch()
    except OSError as error:
        print(f'  warning: releases: {error}; using the last answer', file=sys.stderr)
        return json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else []


def mdx(body: str) -> str:
    """A release's notes as MDX: headings one level down (the page has its own), literals escaped."""
    text = EMOJI.sub('', body.replace('\r\n', '\n')).strip()
    text = re.sub(r'^(#{1,5}) ', lambda m: '#' + m[1] + ' ', text, flags=re.M)
    text = re.sub(r'^#{3,} (.*?):?$', r'### \1', text, flags=re.M)
    parts = re.split(r'(`[^`\n]*`)', text)  # code spans stay as they are
    return ''.join(p if p.startswith('`') else re.sub(r'(?<!\\)([{}<])', r'\\\1', p) for p in parts)


def write() -> int:
    found = [r for r in releases() if not r['draft'] and not r['prerelease']]
    sections = []
    for release in found:
        title = release['tag_name']
        date = datetime.fromisoformat(release['published_at'].replace('Z', '+00:00'))
        sections.append(f'## {title}\n\n{date.day} {date:%B %Y}\n\n{mdx(release["body"] or "")}\n')
    url = f'https://github.com/{REPOSITORY}/releases'
    OUT.write_text(HEAD.format(url=url) + '\n'.join(sections), encoding='utf-8')
    return len(found)
