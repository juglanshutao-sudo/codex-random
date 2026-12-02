"""Can exact curves and point-attached nested components be audited from a binary?"""
from pathlib import Path
from fontTools.pens.boundsPen import BoundsPen, ControlBoundsPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

with TTFont(Path(__file__).resolve().parents[1] / "examples" / "adversary.ttf") as font:
    glyf = font["glyf"]
    for name, expected in [("arch", (750, 1500)), ("attached", (820, 820)), ("stack", (980, 980))]:
        coords, ends, flags = glyf[name].getCoordinates(glyf)
        flat = Glyph()
        flat.coordinates, flat.endPtsOfContours, flat.flags = coords, ends, flags
        flat.numberOfContours = len(ends)
        pens = [BoundsPen(None), ControlBoundsPen(None)]
        for pen in pens:
            flat.draw(pen, glyf)
        observed = tuple(pen.bounds[3] for pen in pens)
        assert observed == expected, (name, observed, expected)
        print(f"{name}: outline top {observed[0]:g}, control top {observed[1]:g}")
