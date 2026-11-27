"""Read one SGIS grid item of one year from the 100 m frame (data_work/grid100/sgis_{item}.npz, written by grid_sgis.py).

The .npz holds, per year, the flat indices of the non-empty cells (y{year}_idx) and their values (y{year}_val);
negative values mark cells suppressed for confidentiality (fewer than 5 units) and are set to `na`.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import paths

GRID = os.path.join(paths.WORK, "grid100")


def sgis(item, year, shape, na=2.5):
    z = np.load(os.path.join(GRID, f"sgis_{item}.npz"))
    a = np.zeros(shape[0] * shape[1], np.float32)
    v = z[f"y{year}_val"]
    a[z[f"y{year}_idx"]] = np.where(v < 0, na, v)
    return a.reshape(shape)
