"""Rebuild the two example tiles from Matplotlib's Jacksboro terrain (NumPy)."""
import sys
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parent
with np.load(sys.argv[1]) as archive:
    crop = archive["elevation"][50:66,20:44]
    west, east = crop[:,:14].copy(), crop[:,10:].copy()
west[8,11] = -9
east[4,3] = -32768
east[2,0] += 7
for name,data,form,x,y,missing in [
        ("west",west,"corner",0,0,-9), ("east",east,"center",10.5,0.5,-32768)]:
    with (folder/f"{name}.asc").open("w") as out:
        out.write(f"ncols 14\nnrows 16\nxll{form} {x}\nyll{form} {y}\n"
                  f"cellsize 1\nNODATA_value {missing}\n")
        np.savetxt(out,data,fmt="%d")
