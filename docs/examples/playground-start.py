# title: Sales by channel
# data: none
# guide: /docs/quickstart
import pandas as pd
from notecharts import bar

sales = pd.DataFrame({
    "month": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
    "online": [42, 48, 55, 61, 70, 82],
    "in store": [58, 54, 57, 52, 50, 49],
})

bar(sales, x="month", y=["online", "in store"], stack=True,
    title="Sales by channel", theme="editorial")
