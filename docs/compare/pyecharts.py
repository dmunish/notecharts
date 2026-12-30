import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Scatter

url = "https://cdn.jsdelivr.net/npm/vega-datasets@2/data/penguins.json"
penguins = pd.read_json(url)

chart = Scatter()
for species, group in penguins.dropna(subset=["Body Mass (g)"]).groupby("Species"):
    chart.add_xaxis(group["Flipper Length (mm)"].tolist())
    chart.add_yaxis(species, group["Body Mass (g)"].tolist(),
                    label_opts=opts.LabelOpts(is_show=False))
chart.set_global_opts(
    title_opts=opts.TitleOpts(title="Flipper length and body mass of 342 penguins"),
    legend_opts=opts.LegendOpts(pos_top="bottom"),
    xaxis_opts=opts.AxisOpts(type_="value", is_scale=True, name="Flipper Length (mm)",
                             name_location="middle", name_gap=25),
    yaxis_opts=opts.AxisOpts(is_scale=True, name="Body Mass (g)"),
    datazoom_opts=opts.DataZoomOpts(type_="inside", range_start=0, range_end=100),
)
chart.render_notebook()
