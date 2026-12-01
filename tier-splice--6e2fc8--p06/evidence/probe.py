"""Small repeatable V0 counterexample: equal source IDs, two distinct destination spans."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from timeline import project

observed = {}
for segment, source_window, at in [('opening', (250, 900), 0), ('return', (400, 1300), 900)]:
    observed[(segment, 'a1')] = project((100, 1100), source_window, at)
assert list(observed.values()) == [(0, 650), (900, 1600)]
assert project((0, 250), (250, 900), 0) is None
for key, span in observed.items():
    print(*key, *span)
print('exact cut touch: excluded')
