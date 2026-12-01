"""V0: quantify the long-run effect of rounding a lenticule to whole pixels."""
from fractions import Fraction

pitch = Fraction(600, 1) / Fraction("50.2")
frames = 4
columns = 1200
ideal, rounded = [], []
for x in range(columns):
    center = Fraction(2 * x + 1, 2)
    ideal.append(int((center / pitch % 1) * frames))
    rounded.append(int((center / round(pitch) % 1) * frames))
print("requested raster 600 PPI; lens 50.2 LPI; views 4; width 1200 px")
print("exact period", pitch, "rounded period", round(pitch))
print("first disagreement", next(i for i, (a, b) in enumerate(zip(ideal, rounded)) if a != b))
print("different assigned columns", sum(a != b for a, b in zip(ideal, rounded)), "/", columns)
print("accumulated pitch drift (lens cycles at page edge)", float(columns / pitch - columns / round(pitch)))
