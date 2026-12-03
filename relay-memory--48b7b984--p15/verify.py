"""Author verification, covering normal CLI entry points, determinism, boundaries and fixtures."""
import argparse
import csv
import gzip
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(script, *args, expected=0):
    p = subprocess.run([sys.executable, "-B", str(ROOT / script), *map(str,args)], text=True,
                       capture_output=True, env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    if p.returncode != expected:
        raise RuntimeError(f"{script} returned {p.returncode}: {p.stderr}")
    return p


def verify():
    with TemporaryDirectory(prefix="relay-p15-") as tmp:
        work = Path(tmp)
        run("pilot.py", work/"pilot.csv")
        assert (work/"pilot.csv").read_bytes() == (ROOT/"evidence/v0/pilot.csv").read_bytes()
        for name in ("nested","two"):
            run("relay.py",ROOT/"inputs"/(name+".json"),work/name)
            reference = ROOT/"evidence"/("demo" if name=="nested" else "two")
            for artifact in reference.iterdir():
                assert (work/name/artifact.name).read_bytes()==artifact.read_bytes()
        loops = json.loads((work/"two/loops.json").read_text())
        assert [x["absolute_closed_area"] for x in loops] == ["8","8",None]
        assert loops[2]["hamming"] == 2
        with (work/"nested/events.csv").open() as f:
            events = list(csv.DictReader(f))
        at_two = [e for e in events if e["step"]=="1" and e["field"]=="2"]
        assert len(at_two)==1 and json.loads(at_two[0]["flips"])==["a","c"]
        template=json.loads((ROOT/"inputs/two.json").read_text())
        failure_inputs = [
            {**template,"relays":[{"id":"a","beta":2,"alpha":2,"weight":1}]},
            {**template,"relays":[{"id":"a","beta":0,"alpha":2,"weight":0}]},
            {**template,"relays":template["relays"]*2},
            {**template,"drive":[0,1]},
            {**template,"drive":[-1,1.25]},
            {**template,"loops":[[0,7]]},
            {**template,"loops":[[0,1]]},
            {**template,"drive":[-1,"3/0"]},
            {"relays":[],"drive":[]},
        ]
        for no,invalid in enumerate(failure_inputs):
            sample=work/f"invalid{no}.json"
            sample.write_text(json.dumps(invalid))
            p=run("relay.py",sample,work/"invalid-output",expected=2)
            assert "input/output error" in p.stderr and not (work/"invalid-output").exists()
        run("study.py",work/"grid")
        for artifact in (ROOT/"evidence/grid").iterdir():
            if artifact.name.endswith(".gz"):
                # CSV bytes are portable even if zlib's compression changes across platforms.
                with gzip.open(artifact,"rb") as a, gzip.open(work/"grid"/artifact.name,"rb") as b:
                    assert a.read()==b.read()
            else:
                assert artifact.read_bytes()==(work/"grid"/artifact.name).read_bytes()
        from check_hidden import audit
        for script, design, folder in [("observe.py","observability","observability"),
                                       ("calibrate.py","nested","calibration")]:
            run(script, ROOT/"inputs"/(design+".json"), work/folder)
            for artifact in (ROOT/"evidence"/folder).iterdir():
                assert artifact.read_bytes() == (work/folder/artifact.name).read_bytes()
        audit(ROOT/"inputs/observability.json",work/"observability")
        result = json.loads((work/"grid/summary.json").read_text())
        assert result["histories"]==8750 and result["returns_checked"]==210
        print(f"Matched pilot, 2 demo bundles and 4 grid artifacts. Rejected {len(failure_inputs)} invalid inputs.")
        print("Observed simultaneous flips at H=2; closed areas 8, 8; open comparison has Hamming distance 2.")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    verify()
