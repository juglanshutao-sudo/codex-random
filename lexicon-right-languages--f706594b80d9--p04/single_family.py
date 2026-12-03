"""Reproduce the single-family boundary condition raised by the independent review."""
import csv
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from study import generate, measurements


def run():
    with TemporaryDirectory() as tmp:
        for pct in (0, 100):
            case = generate(families=1, shuffle=pct)
            values = measurements(case.words, Path(tmp))
            yield dict(shuffled_pct_each_slot=pct, selected_per_slot=case.selected_per_slot,
                       touched_stems=case.touched_stems, changed_stems=case.changed_stems,
                       distinct_bundles=case.distinct_bundles, words=len(case.words),
                       corpus_sha256=sha256(b"\n".join(case.words) + b"\n").hexdigest(),
                       dfa_sha256=sha256((Path(tmp) / "dfa.lxr").read_bytes()).hexdigest(), **values)


if __name__ == "__main__":
    rows = list(run())
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
