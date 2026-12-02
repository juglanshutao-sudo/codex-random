"""Optional independent per-entry and reciprocity verification on archived files."""
import csv
from pathlib import Path
import math
import numpy as np
import skrf as rf

ROOT = Path(__file__).resolve().parents[1]
original = rf.Network(str(ROOT / "fixtures/thru-100-excerpt.s2p"))
export = ROOT / "evidence/measured"
restored = rf.Network(str(export / "normalized.s2p"))
with (export / "points.csv").open() as handle:
    rows = list(csv.DictReader(handle))
cells = np.array([[[complex(float(r[f"s{i}{j}_re"]), float(r[f"s{i}{j}_im"]))
                    for j in (1, 2)] for i in (1, 2)] for r in rows])
np.testing.assert_array_equal(restored.f, original.f)
np.testing.assert_array_equal(restored.z0, original.z0)
np.testing.assert_array_equal(restored.s, original.s)
np.testing.assert_array_equal(cells, original.s)
for i, r in enumerate(rows):
    assert float(r["frequency_hz"]) == original.f[i]
    np.testing.assert_allclose([float(r["rl1_db"]), float(r["rl2_db"])],
                               -20*np.log10(np.abs(original.s[i].diagonal())), rtol=1e-14)
    assert math.isclose(float(r["reciprocity_abs"]), abs(original.reciprocity[i, 0, 1]), rel_tol=1e-14)
print(f"scikit-rf {rf.__version__}: {len(rows)} frequencies; {cells.size} complex entries; "
      "input / CSV / normalized S identical; z0, frequency, 303 metrics verified")
