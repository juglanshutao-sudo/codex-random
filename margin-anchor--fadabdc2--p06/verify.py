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


def verify_editor_review(folder):
    receipt = folder/"editor.json"
    recorded = json.loads((ROOT/"evidence/gettysburg-decision.json").read_bytes())
    call("margin_anchor.py","decide","evidence/gettysburg.json","--item","3","--start","153",
         "--reviewer",recorded["reviewer"],"--reason",recorded["reason"],"--out",receipt)
    assert receipt.read_bytes() == (ROOT/"evidence/gettysburg-decision.json").read_bytes()

    def replay(old, new, notes, output, *extra, success=True):
        return call("margin_anchor.py","compare",old,new,notes,"--old-source",OLD,"--new-source",NEW,
                    "--decision",receipt,*extra,"--out",output,success=success)

    old = ROOT/"examples/nicolay.txt"
    new = ROOT/"examples/hay.txt"
    notes = ROOT/"examples/annotations.json"
    resolved = folder/"resolved.json"
    replay(old,new,notes,resolved)
    assert resolved.read_bytes() == (ROOT/"evidence/gettysburg-adjudicated.json").read_bytes()
    page = call("margin_anchor.py","export",resolved)
    assert page.stdout == (ROOT/"evidence/adjudicated-page.json").read_bytes()
    items = json.loads(page.stdout)["items"]
    original = json.loads(notes.read_bytes())["items"]
    assert [a["id"] for a in items] == [original[i]["id"] for i in (0,2,3)]
    row = json.loads(resolved.read_bytes())["review"][3]
    assert row["automatic_status"] == "review" and row["status"] == "editor-confirmed"
    qs, ps = items[2]["target"]["selector"]
    assert (ps["start"],ps["end"]) == (153,178)
    assert new.read_text()[153:178] == qs["exact"] == "all men are created equal"
    assert items[2]["body"] == original[3]["body"]
    # The following source has identical logical text but different raw bytes.
    crlf = folder/"hay-crlf.txt"
    crlf.write_bytes(new.read_bytes().replace(b"\n",b"\r\n"))
    changed = folder/"nicolay-revision.txt"
    changed.write_bytes(old.read_bytes()+b"\n")
    renamed = folder/"different-body.json"
    original[3]["body"]["value"] += " Later clarification."
    renamed.write_text(json.dumps(original))
    refused = folder/"stale-output.json"
    for a,b,c in [(old,crlf,notes),(changed,new,notes),(old,new,renamed)]:
        result = replay(a,b,c,refused,success=False)
        assert b"different comparison" in result.stderr and not refused.exists()
    conflict = replay(old,new,notes,refused,"--decision",receipt,success=False)
    assert b"multiple decisions" in conflict.stderr and not refused.exists()


def main():
    tests = unittest.defaultTestLoader.discover(str(ROOT/"tests"))
    if not unittest.TextTestRunner(verbosity=1).run(tests).wasSuccessful():
        return 1
    assert call("evidence/spike.py").stdout == (ROOT/"evidence/spike.json").read_bytes()
    with tempfile.TemporaryDirectory() as d:
        verify_editor_review(Path(d))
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
    print("Editorial replay confirmed [153, 178); byte-altered snapshots, edited note and duplicate receipts rejected without partial output.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
