"""Exercise the narrow-notch input and two late failures through the real entry point."""
import contextlib
import csv
import hashlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np

import experiment


def digest(directory):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.iterdir())}


def run(args, failure=None):
    with patch.object(sys,"argv",["experiment.py",*map(str,args)]):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            if failure is None:
                experiment.main()
                return
            with failure:
                try:
                    experiment.main()
                except SystemExit as exc:
                    assert exc.code == 2
                else:
                    raise AssertionError("injected failure did not stop publication")


def main():
    with tempfile.TemporaryDirectory(prefix="phase-regression-") as root:
        target = Path(root)/"results"
        run(["--out",target,"--groups","[[0.99999999],[0.99999999],[0.99999999]]","--mask","0"])
        with (target/"amplitude.csv").open() as f:
            dc=float(next(csv.DictReader(f))["amplitude"])
        np.testing.assert_allclose(dc,(1-.99999999)**3,rtol=5e-15,atol=0)
        snapshot=digest(target)
        for fault in [patch("figures.audio_example",side_effect=OSError("injected audio write failure")),
                      patch("publish.exchange_linux",side_effect=OSError("injected directory switch failure"))]:
            run(["--out",target],fault)
            assert digest(target)==snapshot
        print("three near-unit roots, exit=0, DC=",repr(dc))
        print("prior bundle retained across injected audio write and directory-switch failures;",
              len(snapshot),"files byte-identical")
        summary=json.loads((target/"summary.json").read_text())
        print("narrow-notch coefficient error",summary["reconstruction"]["coefficient_error"])
    with (Path(__file__).parent/'results'/'sweep.csv').open() as stream:
        rows=[row for row in csv.DictReader(stream) if float(row['floor'])==0]
    failures=[row for row in rows if row["root_status"]=="outside"]
    stress=next(row for row in failures if row["radius"]=="0.9999" and row["N"]=="256" and row["bin_offset"]=="0.0")
    print("outside-root cases",len(failures),"/",len(rows),
          "max radius",max(float(row['max_root_radius']) for row in rows))
    print("N=256, r=.9999, aligned, max root radius",stress["max_root_radius"])
    assert len(failures)==18 and 1.027 < float(stress['max_root_radius']) < 1.029


if __name__ == "__main__":
    main()
