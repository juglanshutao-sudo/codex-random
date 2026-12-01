"""Replay evidence and check the real example through the public process interface."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
OLD = "https://www.loc.gov/exhibits/gettysburg-address/ext/trans-nicolay-copy.html"
NEW = "https://www.loc.gov/exhibits/gettysburg-address/ext/trans-hay-draft.html"


def call(*args, success=True):
    run = subprocess.run([sys.executable, "-B", *map(str,args)], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if success != (run.returncode == 0):
        raise AssertionError((run.args,run.returncode,run.stderr.decode()))
    return run


def main():
    tests = unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    if not unittest.TextTestRunner(verbosity=1).run(tests).wasSuccessful():
        return 1
    assert call("evidence/spike.py").stdout == (ROOT/"evidence/spike.json").read_bytes()
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)/"bundle.json"
        args = ["margin_anchor.py","compare","examples/nicolay.txt","examples/hay.txt",
                "examples/annotations.json","--old-source",OLD,"--new-source",NEW,"--out",out]
        call(*args)
        assert out.read_bytes() == (ROOT/"evidence/gettysburg.json").read_bytes()
        bundle = json.loads(out.read_bytes())
        assert bundle["summary"] == {"confirmed":2,"review":1,"lost":1}
        call(*args, success=False)
        assert out.read_bytes() == (ROOT/"evidence/gettysburg.json").read_bytes()
        page = Path(d)/"confirmed.json"
        call("margin_anchor.py","export",out,"--out",page)
        assert page.read_bytes() == (ROOT/"evidence/confirmed.json").read_bytes()
        # Independent output oracle using plain slicing, with no project imports.
        new = (ROOT/"examples/hay.txt").read_text()
        original = json.loads((ROOT/"examples/annotations.json").read_bytes())["items"]
        for a in json.loads(page.read_bytes())["items"]:
            qs, ps = a["target"]["selector"]
            start, end = ps["start"], ps["end"]
            assert new[start:end] == qs["exact"]
            assert new[:start].endswith(qs["prefix"]) and new[end:].startswith(qs["suffix"])
            assert a["target"]["source"] == NEW
            assert next(x["body"] for x in original if x["id"] == a["id"]) == a["body"]
        rerun = call("margin_anchor.py","compare","examples/hay.txt","examples/hay.txt",
                     page,"--old-source",NEW,"--new-source",NEW)
        assert json.loads(rerun.stdout)["summary"] == {"confirmed":2}
        no_matches = Path(d)/"empty.json"
        no_matches.write_text("[]")
        empty = Path(d)/"empty-bundle.json"
        call("margin_anchor.py","compare","examples/hay.txt","examples/hay.txt",no_matches,
             "--old-source",OLD,"--new-source",NEW,"--out",empty)
        assert json.loads(empty.read_bytes())["page"] is None
        call("margin_anchor.py","export",empty,success=False)
    print("V0 cases replayed; two real editions, two confirmed targets, one lost quote, "
          "one contextual mismatch; unchanged-revision round trip and no-clobber checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
