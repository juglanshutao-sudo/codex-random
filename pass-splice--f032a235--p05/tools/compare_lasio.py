"""Optional independent per-file reader cross-check (requires lasio 0.32)."""
from pathlib import Path
import sys
import math
import lasio

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from las_data import read_las

for path in sorted((root/"examples").glob("*/*.las")):
    source = read_las(path)
    reference = lasio.read(str(path), null_policy="strict")
    assert [c.name for c in source.curves] == [c.original_mnemonic for c in reference.curves]
    assert len(source.records) == reference.data.shape[0]
    for rec, row in zip(source.records,reference.data):
        for value, other in zip(rec.values,row):
            assert (math.isnan(other) if value == source.null else float(value) == other), (path,rec.first,value,other)
    print(f"{path.relative_to(root)}  {reference.data.size} cells agree with lasio {lasio.__version__}")
