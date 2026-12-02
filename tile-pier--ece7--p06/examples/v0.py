"""Independent, countable spike: z=2, dateline, one gap and an empty z=30."""
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geometry import windows

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE tiles(x, tms_y)")
db.executemany("INSERT INTO tiles VALUES(?,?)", [(0, 1), (0, 2), (3, 2)])
missing = []
for window in windows(2, [170, -10, -170, 10]):
    offset = 0
    for x, tms in db.execute("SELECT x,tms_y FROM tiles WHERE x BETWEEN ? AND ? ORDER BY x,tms_y",
                             (window.x0, window.x1)):
        y = 3 - tms
        index = window.offset(x, y)
        missing.extend(window.gap(offset, index))
        offset = index + 1
    missing.extend(window.gap(offset, window.size))
assert [(r.x0, r.x1, r.y0, r.y1) for r in missing] == [(3, 3, 2, 2)]
print("z=2 dateline: 4 requested, 3 present, missing XYZ 2/3/2")
world, = windows(30, [-180, -90, 180, 90])
rectangles = list(world.gap(0, world.size))
assert rectangles == [world]
print(f"z=30 empty world: {world.size} missing tiles encoded in {len(rectangles)} rectangle")
