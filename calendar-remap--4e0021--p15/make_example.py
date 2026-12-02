"""Build original synthetic CF-style training data, no external data download."""
import argparse
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file


def make(path):
    # One absent interval and two consecutive missing samples exercise all three statuses.
    days = np.array([d for d in range(360) if d != 130], dtype=int)
    with netcdf_file(path, "w") as f:
        f.Conventions = "CF-1.12"
        f.title = "Original simulated 360-day forcing; artificial test data"
        f.createDimension("time", len(days))
        f.createDimension("nv", 2)
        tm = f.createVariable("time", "d", ("time",))
        tm.units, tm.calendar, tm.bounds = "days since 2000-01-01", "360_day", "time_bounds"
        tm[:] = days + 0.5
        bt = f.createVariable("time_bounds", "d", ("time", "nv"))
        bt[:] = np.column_stack((days, days+1))
        rain = f.createVariable("rain", "d", ("time",))
        rain.units, rain.cell_methods, rain._FillValue = "mm", "time: sum", np.float64(-9999)
        rain.long_name = "artificial interval precipitation amount"
        rain[:] = np.where(np.isin(days, [180,181]), -9999., np.where(days == 59, 61., np.where(days % 11 == 0, 2., 0.)))
        temp = f.createVariable("temperature", "d", ("time",))
        temp.units, temp.cell_methods, temp._FillValue = "K", "time: mean", np.float64(-9999)
        temp[:] = np.where(np.isin(days, [180,181]), -9999., np.where((days >= 170) & (days < 190), 298., 280.))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if args.output.exists():
        p.error("output already exists")
    make(args.output)
