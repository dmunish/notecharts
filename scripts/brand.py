"""The brand's colours, by role: the one place the README's pictures take them from.

Nothing else is a brand colour. Blue and teal are for fills and marks; the one that is also text is blue
on light paper. A line or a card's edge is the text colour at LINE's strength.
"""

WHITE = "#ffffff"
LIGHT = {"paper": "#f6f4ee", "text": "#101116", "muted": "#616166", "quiet": "#97979b", "blue": "#1f2bff", "teal": "#00cf9b"}
DARK = {"paper": "#101116", "text": "#f6f4ee", "muted": "#97979b", "quiet": "#97979b", "blue": "#3f4cff", "teal": "#5ef2c2"}
LINE = 0.14

# A whole, for the banner's fades and scales of values: its inner colours are never used alone.
RAMP = [LIGHT["text"], "#0a0f8c", LIGHT["blue"], "#1583ee", "#3cc8b4", LIGHT["paper"]]
