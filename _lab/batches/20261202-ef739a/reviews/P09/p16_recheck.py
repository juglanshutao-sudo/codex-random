"""P16 follow-up on V2/V3. Run against an extracted P09 project."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

p = Path(sys.argv[1])
def compare(left, right, status):
    run = subprocess.run([sys.executable, "-B", str(p/"lineage.py"), str(left), str(right), "--strict", "--json"],
                         capture_output=True, text=True)
    assert run.returncode == status, (run.returncode, run.stderr)
    return json.loads(run.stdout)

rfc, = compare(p/"examples/rfc-left.vcf",p/"examples/rfc-right.vcf",0)["events"]
witnesses = {(w["pid"],w["source"]):(w["left"],w["right"]) for w in rfc["identity_witnesses"]}
assert witnesses == {
    ("4","urn:uuid:42bcd5a7-1699-4514-87b4-056edf68e9cc"):([5],[]),
    ("5","urn:uuid:3eef374e-7179-4196-a914-27358c3e6527"):([5],[5]),
    ("5","urn:uuid:0c75c629-6a8d-4d5e-a07f-1bb35846854d"):([],[5])}
print("RFC shared/left/right witnesses", witnesses)

def card(uid, fields):
    return "\r\n".join(["BEGIN:VCARD","VERSION:4.0","UID:urn:example:"+uid,"FN:Independent",*fields,"END:VCARD",""])

with tempfile.TemporaryDirectory() as temp:
    left,right = (Path(temp)/s for s in ("a.vcf","b.vcf"))
    a = card("a",["EMAIL;PID=13.7,21.4:a@old.test","CLIENTPIDMAP:7;urn:z:alpha","CLIENTPIDMAP:4;urn:z:beta"])
    b = card("b",["EMAIL;PID=13.7:b@same.test","CLIENTPIDMAP:7;urn:z:alpha"])
    ar = card("a",["CLIENTPIDMAP:1;urn:z:alpha","CLIENTPIDMAP:6;urn:z:beta","EMAIL;PID=13.1:a1@new.test",
                  "EMAIL;PID=21.6:a2@new.test"])
    left.write_text(a+b)
    right.write_text(b+ar)
    report = compare(left,right,1)
    assert report["counts"] == {"ambiguous":1,"unchanged":1} and not report["diagnostics"]
    by_uid = {e["uid"]: e for e in report["events"]}
    for uid, expected in {"urn:example:a":[("13",5,14),("21",5,15)],"urn:example:b":[("13",13,5)]}.items():
        event = by_uid[uid]
        result = [(w["pid"],*w["left"],*w["right"]) for w in event["identity_witnesses"]]
        assert result == expected,(uid,result)
    print("two cards, reversed order", report["counts"], "3 scoped witnesses")
    right.write_text(b+ar.replace("PID=13.1:",'PID="13.1":'))
    quoted = compare(left,right,1)
    bad = [d for d in quoted["diagnostics"] if d["code"] == "invalid-pid"]
    assert [(d["side"],d["line"]) for d in bad] == [("right",14)]
    assert any(e["uid"]=="urn:example:b" and e["status"]=="unchanged" for e in quoted["events"])
    assert all(w["pid"] != "13" or 14 not in w["right"] for e in quoted["events"] for w in e["identity_witnesses"])
    print("quoted PID diagnostic",bad[0])
