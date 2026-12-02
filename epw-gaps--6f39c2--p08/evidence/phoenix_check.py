"""Check the pinned upstream sample and independently enumerate its civil slots."""
import calendar
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from epw_gaps import FIELDS, audit

DIGEST = "aa7edb5eb1adb620c703932f8b9457a092ba232a31ec47e185803b132aff2906"
if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST, "supply the pinned Phoenix file"
    rows = list(csv.reader(data.decode("ascii").splitlines()))[8:]
    observed = [tuple(map(int, r[1:4])) for r in rows]
    expected = [(m, d, h) for m in range(1, 13)
                for d in range(1, calendar.monthrange(1999, m)[1] + 1) for h in range(1, 25)]
    assert expected == observed
    result = audit(data, list(FIELDS), range(1, 13))
    assert all(m["ok"] == m["expected"] for m in result["monthly"])
    assert not result["issues"] and not result["file_order_reversals"]
    result = dict(sha256=DIGEST, rows=len(rows), monthly_field_rows=len(result["monthly"]),
                  issue_runs=len(result["issues"]), distinct_source_years=sorted({int(r[0]) for r in rows}),
                  global_horizontal_zero_hours=sum(float(r[13]) == 0 for r in rows))
    print(json.dumps(result, indent=2))
