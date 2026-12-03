"""Independent pre-edit audit. Run from a checkout of the project."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

with TemporaryDirectory() as scratch:
    tmp = Path(scratch)
    root = tmp / "raw"
    def put(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))
    put(root / "dataset_description.json", {"BIDSVersion":"1.11.2","Name":"Independent raw","DatasetType":"raw"})
    target = "task-memory_bold.json"
    orig = {"RepetitionTime":1.6, "Nested":{"a":1, "b":2}, "Flag":False, "Nullable":None}
    proposal = {"RepetitionTime":1.8, "Nested":{"b":2}, "Flag":0, "Nullable":None}
    put(root / target, orig)
    put(tmp / "proposal.json", proposal)
    def image(sub, task, run="01"):
        base = f"sub-{sub}_ses-A_task-{task}_run-{run}_bold"
        d = root / f"sub-{sub}" / "ses-A" / "func"
        d.mkdir(parents=True, exist_ok=True)
        file = d / (base + ".nii.gz")
        file.write_bytes(b"not opened")
        return file
    a = image("01","memory")
    b = image("02","memory")
    c = image("02","rest")
    side = b.parent / "sub-02_ses-A_task-memory_bold.json"
    put(side, {"RepetitionTime":2.4, "Nested":{"c":3}})
    derived = root / "derivatives" / "trial" / "sub-09" / "func" / "sub-09_task-memory_bold.nii"
    derived.parent.mkdir(parents=True)
    derived.touch()
    def invoke(label, edit=target, key=None, expect=0):
        dest = tmp / label
        p = subprocess.run([sys.executable,"-B","impact.py",root,edit,tmp/"proposal.json","--out",dest]
                           + (["--key",key] if key else []), text=True,capture_output=True)
        print(label, "exit", p.returncode)
        if p.stderr: print(p.stderr.strip().replace(str(tmp),"<tmp>"))
        assert p.returncode == expect
        if expect == 2:
            assert not dest.exists()
            return
        report = json.loads((dest / "impact.json").read_bytes())
        with (dest / "impact.csv").open() as f:
            csv_rows = list(csv.DictReader(f))
        for s in report["scans"]:
            rows = [x for x in csv_rows if x["scan"] == s["scan"]]
            assert rows and all(x["scan_outcome"] == s["outcome"] for x in rows)
            for k in s["keys"]:
                row = next(x for x in rows if x["key"] == k["key"])
                assert json.loads(row["after_chain_json"]) == k["after"]
                assert json.loads(row["before_chain_json"]) == k["before"]
            print(s["scan"], s["outcome"], [(k["key"],k["outcome"]) for k in s["keys"]])
        assert report["original_sha256"][edit] == hashlib.sha256((root / edit).read_bytes()).hexdigest()
        return report
    doc = invoke("initial")
    assert len(doc["scans"]) == 3
    docs = {d["scan"]: {k["key"]:k for k in d["keys"]} for d in doc["scans"]}
    ak = docs[a.relative_to(root).as_posix()]
    bk = docs[b.relative_to(root).as_posix()]
    assert ak["Flag"]["outcome"] == "value_changed" and ak["Flag"]["before"][-1]["value"] is False
    assert type(ak["Flag"]["after"][-1]["value"]) is int
    assert ak["Nested"]["after"][-1]["value"] == {"b":2}
    assert bk["Nested"]["outcome"] == bk["RepetitionTime"]["outcome"] == "protected"
    assert ak["Nullable"]["after"][-1]["value"] is None
    assert doc["counts"] == {"out_of_scope":1,"value_changed":2}
    put(tmp/"proposal.json", {"RepetitionTime":1.6, "Nullable":None})
    source_only = invoke("local",side.relative_to(root).as_posix(),"Nullable")
    assert source_only["counts"] == {"out_of_scope":2,"source_only":1}
    tie = b.parent / "sub-02_ses-A_run-01_bold.json"
    put(tie, {"EchoTime":0.02})
    assert invoke("tie", expect=1)["counts"]["ambiguous"] == 1
    tie.unlink()
    (tmp/"proposal.json").write_text('{"RepetitionTime":1, "RepetitionTime":2}')
    invoke("duplicate", expect=2)
    put(tmp/"proposal.json", {"EchoTime":0.03})
    idx = "task-memory_run-1_bold.json"
    put(root / idx, {"EchoTime":0.02})
    print("mixed index spellings",invoke("padding", idx)["counts"])
