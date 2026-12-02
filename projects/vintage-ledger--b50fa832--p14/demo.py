"""Reproduce both worked examples in a new directory."""
from contextlib import closing
from pathlib import Path
import sys

import ledger as L
import vintage

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/"examples"/"philly"))
from prepare import prepare

def demo(dest):
    dest.mkdir(parents=True, exist_ok=False)
    db = dest/"receipts.sqlite"
    L.initialize(db, "USD receipts", 2, "day", "month")
    with closing(L.connect(db)) as con:
        source = ROOT/"examples"/"receipts"
        for day, mode, filename in [("2025-04-02","full","april"), ("2025-02-04","full","february"),
                                    ("2025-03-06","patch","march")]:
            path = source/(filename+".csv")
            L.ingest(con, day, mode, path.name, path.read_bytes())
        args = dict(old="2025-03-06", new="2025-04-02", start="2025-01", end="2025-02")
        vintage.export(con, dest/"receipts.zip", args)
    raw = dest/"philly-csv"
    prepare(raw)
    db = dest/"philly.sqlite"
    L.initialize(db, "billions of real dollars, seasonally adjusted", 1, "quarter", "quarter")
    with closing(L.connect(db)) as con:
        for path in sorted(raw.glob("*.csv")):
            L.ingest(con, path.stem, "full", path.name, path.read_bytes())
        args = dict(old="2024-Q3", new="2024-Q4", start="2024-Q1", end="2024-Q1")
        vintage.export(con, dest/"philly.zip", args)
    for stem in ("receipts","philly"):
        s = vintage.verify(dest/(stem+".zip"))
        print(f"{stem}: {s['old']} → {s['new']} | {s['before_sum']} → {s['after_sum']} | "
              f"change {s['difference']} {s['config']['unit']} | {s['changed']} changed rows | replay verified")

if __name__ == "__main__":
    if len(sys.argv)!=2:
        sys.exit("usage: python3 demo.py NEW_DIRECTORY")
    demo(Path(sys.argv[1]))
