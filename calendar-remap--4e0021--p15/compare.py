"""Explicit small algorithm comparisons; external packages are not invoked."""
import numpy as np
from calendar_axis import regular
from transfer import remap

source = regular("360_day",2000,2000,"daily")
target = regular("proleptic_gregorian",2000,2000,"daily")
pulse = np.zeros(360)
pulse[59] = 61.
rows,_ = remap("360_day",source,[int(x) for x in pulse],"sum","proleptic_gregorian",target)
print("61 mm on model February 30, other days observed dry")
print("same-month/day relabel, discard invalid dates: 0 mm (Feb 30 absent)")
print("linear day-of-year endpoint interpolation, sum of target samples:",
      f"{np.interp(np.linspace(1,360,366),np.arange(1,361),pulse).sum():.9f} mm")
print("bounded year-fraction transfer, sum and nonzero ordinal amounts:",
      float(sum(row[0] for row in rows)), [(i+1,float(row[0])) for i,row in enumerate(rows) if row[0]])
