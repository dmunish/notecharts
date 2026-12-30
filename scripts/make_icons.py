"""Write the docs site's icons from assets/logo.svg: docs/styles/mark.svg, the shell alone with see-through gaps,
which the site fills with its text colour, and docs/public/favicon.svg, white on blue.

    python scripts/make_icons.py
"""

import re
from pathlib import Path

from brand import LIGHT, WHITE

root = Path(__file__).resolve().parent.parent
logo = (root / "assets" / "logo.svg").read_text(encoding="utf-8")
slices = "".join(f'<path d="{d}"/>' for d in re.findall(r'<path d="([^"]+)"[^>]*class="slice"', logo))
gaps = re.search(r'stroke-width="([\d.]+)"[^>]*class="slice"', logo)[1]


def write(path, view, shapes):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}">{shapes}</svg>\n'
    (root / path).write_text(svg, encoding="utf-8", newline="\n")


write("docs/styles/mark.svg", "185 94 98 116",
      f'<mask id="gaps" maskUnits="userSpaceOnUse" x="180" y="90" width="110" height="130"><g fill="#fff" stroke="#000" '
      f'stroke-width="{gaps}" stroke-linejoin="round">{slices}</g></mask><path mask="url(#gaps)" d="M180 90h110v130h-110z"/>')
write("docs/public/favicon.svg", "164 82 140 140",
      f'<path fill="{LIGHT["blue"]}" d="M164 82h140v140h-140z"/><g fill="{WHITE}" stroke="{LIGHT["blue"]}" '
      f'stroke-width="{gaps}" stroke-linejoin="round">{slices}</g>')
