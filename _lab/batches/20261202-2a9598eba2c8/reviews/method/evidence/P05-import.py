"""Exercise frozen CLI, a blocked write/retry, and an independent GEDCOM reader."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

source = Path(__file__).with_name("P05-source.ged")
third_party_cli = Path(sys.argv[1]).resolve()
def run(args, code=0):
    result = subprocess.run(args, capture_output=True, text=True)
    print(Path(args[0]).name, "exit",result.returncode, result.stderr.strip())
    assert result.returncode == code, result
    return result.stdout
def load_cmd(action, *args, code=0):
    return run([sys.executable,"kinparcel.py",action,*map(str,args)], code)

args = [source,"--seed","@REVIEWA@","--direction","descendants","--generations","5","--private","@REVIEWQ@"]
original = source.read_bytes()
with TemporaryDirectory() as t:
    root = Path(t); share=root/"share"/"family.ged"; audit=root/"private"/"audit.json"
    data = json.loads(load_cmd("preview",*args))
    assert [p["name"] for p in data["selected"]] == ["Indigo /Paper/","Violet /Paper/"]
    settings = [*args,"--out",share,"--audit",audit]
    share.parent.mkdir()
    share.parent.chmod(0o500)
    load_cmd("export",*settings,code=2)
    assert audit.exists() and not share.exists()
    audit_bytes=audit.read_bytes()
    share.parent.chmod(0o700)
    load_cmd("export",*settings)
    exported=share.read_bytes()
    assert b"CANARY" not in exported and b"@REVIEW" not in exported and b"@UNION" not in exported
    assert b"2 PEDI ADOPTED" in exported and b"2 STAT PROVEN" in exported
    assert audit.read_bytes()==audit_bytes and (audit.stat().st_mode&0o777)==0o600
    assert source.read_bytes()==original
    parsed=json.loads(load_cmd("verify",share,"--audit",audit))
    print("own reopen",parsed)
    assert (parsed["people"],parsed["families"],parsed["membership_edges"])==(2,1,2)
    # Independent GEDCOM 7 parser, cross-reference checker, and conversion to 5.5.1.
    foreign=json.loads(run(["node",str(third_party_cli),"check",str(share),"--json"]))
    print("independent checker", {k:foreign.get(k) for k in ("version","people","families","issues")})
    assert (foreign["version"],foreign["people"],foreign["families"])==("7.0",2,1)
    assert all(issue["severity"]!="error" for issue in foreign["issues"])
    converted=root/"downstream.ged"
    run(["node",str(third_party_cli),"convert",str(share),str(converted),"--to","5.5.1"])
    parsed2=json.loads(run(["node",str(third_party_cli),"check",str(converted),"--json"]))
    assert (parsed2["people"],parsed2["families"])==(2,1)
    print("downstream read", parsed2["version"], parsed2["people"], parsed2["families"])
    print("public text",exported.decode(),sep="\n")
    print("private audit SHA-256",hashlib.sha256(audit_bytes).hexdigest())
