"""Replay mixed key errors on a 10,000-parent archive with independent expected outcomes."""
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import dwc_link


def main():
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp)
        shutil.copy(ROOT / "examples/estuary/meta.xml", archive / "meta.xml")
        with (archive / "events.csv").open("w", encoding="utf-8") as fp:
            fp.write("site,event\n")
            for i in range(10000):
                fp.write(f"site,E{i:05}\n")
        with (archive / "specimens.csv").open("w", encoding="latin-1") as fp:
            fp.write("number;remarks;event\n")
            for i in range(10000):
                key = f"E{i:05}"
                if i % 10 == 0:
                    key = " " + key.lower()
                elif i % 10 == 1:
                    key = "absent-" + str(i)
                fp.write(f'{i};seen;"{key}"\n')
        rep = dwc_link.audit(archive)
    handoff = dwc_link.handoff(rep, dwc_link.worklist(rep))
    metrics = Counter()
    for row in handoff["entries"]:
        i = row["lines"][0] - 2
        exact_candidates = row["candidates"]
        hints = row["spelling_hints"]
        if i % 10 == 0:
            assert hints == [{"key": f"E{i:05}", "core_rows": [f"t0.f0.r{i+1}"]}]
            metrics["recoverable_spelling"] += 1
        else:
            assert i % 10 == 1 and hints == []
            metrics["absent_without_hint"] += 1
        assert not exact_candidates
    assert rep["links"] == {"core":10000, "linked":8000, "orphan":2000}
    assert metrics == {"recoverable_spelling":1000, "absent_without_hint":1000}
    print(json.dumps({"links": rep["links"], "hint_check": dict(metrics)}, indent=2))


if __name__ == "__main__":
    main()
