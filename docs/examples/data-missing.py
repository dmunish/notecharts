# title: Leave gaps for missing values
# data: none
# guide: /docs/data

import numpy as np
from notecharts import line

line(x=list(range(8)), y=[3, 4, np.nan, 6, 5, np.nan, 7, 8])
