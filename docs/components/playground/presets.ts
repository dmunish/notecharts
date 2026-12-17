// The examples the playground opens with. Each is a complete script whose last line is a chart.

export const PRESETS = [
  {
    name: "Stacked bars",
    code: `import pandas as pd
from notecharts import bar

sales = pd.DataFrame({
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "online": [42, 48, 55, 61, 70, 82],
    "in store": [58, 54, 57, 52, 50, 49],
})

bar(sales, x="month", y=["online", "in store"], stack=True,
    title="Sales by channel", theme="editorial")
`,
  },
  {
    name: "Small multiples",
    code: `import numpy as np
import pandas as pd
from notecharts import line

rng = np.random.default_rng(7)
weeks = pd.date_range("2025-01-06", periods=26, freq="W-MON")
data = pd.DataFrame({
    "week": np.tile(weeks, 3),
    "region": np.repeat(["North", "South", "West"], 26),
    "orders": np.concatenate([np.cumsum(rng.normal(m, 4, 26)) for m in (3, 1, 2)]) + 100,
})

line(data, x="week", y="orders", facet="region", title="Orders by region")
`,
  },
  {
    name: "ECharts options",
    code: `from notecharts import Chart

Chart({
    "series": [{
        "type": "gauge",
        "progress": {"show": True, "width": 14},
        "axisLine": {"lineStyle": {"width": 14}},
        "detail": {"formatter": "{value}%", "fontSize": 36},
        "data": [{"value": 72, "name": "Uptime"}],
    }],
}, theme="dark")
`,
  },
  {
    name: "Distribution",
    code: `import numpy as np
import pandas as pd
from notecharts import histogram

rng = np.random.default_rng(1)
heights = pd.DataFrame({
    "height": np.concatenate([rng.normal(164, 7, 400), rng.normal(178, 7, 400)]),
    "group": ["A"] * 400 + ["B"] * 400,
})

histogram(heights, x="height", group="group", bins=30, theme="studio")
`,
  },
];
