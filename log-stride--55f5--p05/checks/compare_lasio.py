"""Optional independent oracle: pip install lasio==0.32; pass one or more LAS paths."""
from pathlib import Path
import hashlib
import json
import sys
import lasio
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from logstride import measure

for filename in sys.argv[1:]:
    path = Path(filename)
    ref = lasio.read(str(path), engine="normal", null_policy="strict")
    audit = measure(path)
    np.testing.assert_array_equal([c["null_samples"] for c in audit["curves"]],
                                  np.isnan(ref.data).sum(axis=0))
    assert audit["samples"] == len(ref.index)
    assert float(audit["first_depth"]) == ref.index[0]
    assert float(audit["last_depth"]) == ref.index[-1]
    assert [c["mnemonic"] for c in audit["curves"]] == [c.original_mnemonic for c in ref.curves]
    assert [c["unit"] for c in audit["curves"]] == [c.unit for c in ref.curves]
    print(json.dumps(dict(oracle=f"lasio {lasio.__version__}", source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                          rows=ref.data.shape[0], columns=ref.data.shape[1], depths=ref.index.tolist(),
                          nulls_by_column=np.isnan(ref.data).sum(axis=0).tolist(),
                          observed_runs=len(audit["intervals"]), findings=[r["code"] for r in audit["issues"]])))
