# title: What one scatter plot of 100,000 points adds to a notebook
# data: none
# guide: /features#how-it-compares
import pandas as pd
from notecharts import bar

sizes = pd.DataFrame({"library": ["pyecharts", "Altair", "Plotly", "notecharts"],
                      "MB": [11.9, 3.1, 2.1, 0.5]})

bar(sizes, x="library", y="MB", horizontal=True,
    title="What one scatter plot of 100,000 points adds to a notebook (MB)",
    options={"series": {"label": {"show": True, "position": "right"}}})
