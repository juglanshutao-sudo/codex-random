"""Open the downloaded TextGrid in the Praat engine used by Parselmouth."""
from pathlib import Path

import parselmouth
from parselmouth.praat import call

grid = parselmouth.read(str(Path(__file__).resolve().parent / "evidence/example.TextGrid"))
assert grid.xmin == 0 and grid.xmax == 14
assert call(grid, "Get number of tiers") == 5
assert call(grid, "Get tier name", 3) == 'Words "detail"'
assert call(grid, "Get label of interval", 3, 2) == "garden gate"
assert call(grid, "Get label of interval", 3, 1) == ""
assert call(grid, "Get label of point", 4, 1) == "edit click"
assert call(grid, "Get time of point", 5, 1) == 8.7
assert call(grid, "Get label of point", 5, 1) == "desk cue"
print(f"Praat {parselmouth.PRAAT_VERSION} via Parselmouth {parselmouth.__version__}: bounds, 5 tiers, escaped name, padding, text and coincident point marks passed")
