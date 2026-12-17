"""Write assets/why.svg: the README's three "Why notecharts" cards, in the
brand's sleet, near black and orange.

    python scripts/make_cards.py

GitHub strips styles from README HTML, so coloured cards have to be an
image. The text is HTML in a foreignObject, so it wraps; the README's alt
text carries the same words.
"""

from pathlib import Path

SLEET, BLACK, ORANGE, GREY = "#d4d9d3", "#101210", "#ef6b39", "#2c2f2b"
WIDTH, HEIGHT, GAP = 900, 280, 18
ICONS = {  # Lucide, 24 x 24
    "palette": '<path d="M12 22a1 1 0 0 1 0-20a10 9 0 0 1 10 9a5 5 0 0 1-5 5h-2.25a1.75 1.75 0 0 0-1.4 2.8l.3.4a1.75 1.75 0 0 1-1.4 2.8z"/>'
               '<circle cx="13.5" cy="6.5" r=".5" fill="currentColor"/><circle cx="17.5" cy="10.5" r=".5" fill="currentColor"/>'
               '<circle cx="6.5" cy="12.5" r=".5" fill="currentColor"/><circle cx="8.5" cy="7.5" r=".5" fill="currentColor"/>',
    "blocks": '<path d="M10 22V7a1 1 0 0 0-1-1H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5a1 1 0 0 0-1-1H2"/>'
              '<rect width="8" height="8" x="14" y="2" rx="1"/>',
    "feather": '<path d="M14.086 18.412A2 2 0 0 1 12.67 19H5v-7.672a2 2 0 0 1 .586-1.414L11.75 3.75a6 6 0 1 1 8.49 8.49zM16 8L2 22m15.488-7H9"/>',
}
CARDS = [  # background, text, icon, title, body
    (SLEET, BLACK, ORANGE, "palette", "Designed, not defaulted",
     "Nine looks, from clean light and dark to editorial, academic and ink, each with its own type, spacing, axes and "
     "colour. Titles and legends are fitted to every chart, and 185 palettes are one name away."),
    (BLACK, SLEET, ORANGE, "blocks", "All of ECharts",
     "Sankeys, networks, calendars, maps, polar bars and 3D, with animation throughout. Options are ECharts' own, so "
     "every example in its gallery runs here unchanged, and <code>from_js()</code> converts one for you."),
    (ORANGE, BLACK, BLACK, "feather", "Light in the notebook",
     "Data travels compressed and ECharts loads once per page, so a simple chart adds about 12 KB to a notebook. "
     "Exports to PNG, SVG, GIF and MP4 use a browser you already have."),
]

card_width = (WIDTH - 2 * GAP) / 3
cards = []
for i, (background, text, icon, name, title, body) in enumerate(CARDS):
    x = i * (card_width + GAP)
    edge = f' stroke="{GREY}"' if background == BLACK else ""  # keeps its edge on GitHub's dark page
    cards.append(
        f'<rect x="{x + .5:g}" y=".5" width="{card_width - 1:g}" height="{HEIGHT - 1}" rx="14" fill="{background}"{edge}/>'
        f'<svg x="{x + 26:g}" y="26" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="{icon}" color="{icon}" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'
        f'<foreignObject x="{x + 26:g}" y="66" width="{card_width - 52:g}" height="{HEIGHT - 80}">'
        f'<div xmlns="http://www.w3.org/1999/xhtml" style="color:{text}"><h3>{title}</h3><p>{body}</p></div></foreignObject>'
    )

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">
<style>
div{{font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}}
h3{{font-size:19px;font-weight:700;margin:0 0 8px;letter-spacing:-.01em}}
p{{margin:0}}
code{{font:13px ui-monospace,SFMono-Regular,Consolas,monospace;padding:1px 5px;border-radius:5px;background:rgba(127,127,127,.22)}}
</style>
{"".join(cards)}
</svg>
"""
out = Path(__file__).resolve().parent.parent / "assets" / "why.svg"
out.write_text(svg, newline="\n")
print(f"assets/why.svg: {len(svg) / 1024:.1f} KB")
