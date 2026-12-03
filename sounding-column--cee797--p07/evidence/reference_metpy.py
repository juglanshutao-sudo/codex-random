"""Optional independent baseline. Run with MetPy 1.7.1 from project root."""
import json
from pathlib import Path

import metpy
import metpy.calc as calc
from metpy.units import units

def reference(pressure, dewpoint):
    total = calc.precipitable_water(pressure * units.hPa, dewpoint * units.degC)
    return {"levels": len(pressure), "bottom_hpa": pressure[0], "top_hpa": pressure[-1],
            "pw_mm": total.to("mm").magnitude}

lines = Path("data/AQM00091765_2026010100.txt").read_text().splitlines()
p, td = [], []
for row in lines[1:]:
    pressure = int(row[9:15]) / 100
    if 500 <= pressure <= 1000:
        temp, depression = int(row[22:27]), int(row[34:39])
        assert min(temp, depression) > -8888
        p.append(pressure)
        td.append((temp - depression) / 10)
print(json.dumps({"metpy": metpy.__version__,
                  "documented_example": reference([1000, 950, 900], [20, 15, 10]),
                  "real_same_levels": reference(p, td)}, indent=2))
