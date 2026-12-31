# title: Amazon's share price, 2000 to 2010
# data: stocks
# guide: /docs/bar-charts
import pandas as pd
from notecharts import bar, gradient

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/stocks.csv"
stocks = pd.read_csv(url, parse_dates=["date"])
amazon = stocks[stocks["symbol"] == "AMZN"].assign(month=lambda t: t["date"].dt.strftime("%b %Y"))

bar(amazon, x="month", y="price", theme="dark", options={
    "backgroundColor": "transparent",
    "toolbox": {"show": False},
    "grid": {"left": "6%", "right": "6%", "top": "8%", "bottom": "6%", "containLabel": False},
    "xAxis": {"show": False},
    "yAxis": {"show": False},
    "series": {"itemStyle": {"color": gradient(["#5ef2c2", "#3f4cff"])}, "barWidth": "55%"},
})
