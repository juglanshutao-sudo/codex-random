"""Run the independent once-ledger review cases from any project checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
original = """linear crate : (Ticket * 1);
linear pass : Ticket -o Receipt;
keep open : Open;
goal Open * Receipt;
proof (split crate ticket stub (drop1 stub (pair open (app pass ticket))));
"""
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    source = tmp / "desk.once"
    cert = tmp / "desk.json"
    def run(label, name, args, expect):
        result = subprocess.run([sys.executable, str(root / name), *map(str,args)], cwd=tmp,
                                capture_output=True, text=True, timeout=20)
        lines = (result.stdout + result.stderr).strip().splitlines()
        print(label, result.returncode, " | ".join(lines[:2]))
        assert result.returncode == expect, lines
        return lines

    source.write_text(original)
    lines = run("manual", "ledger.py", ["check",source,"-o",cert],0)
    initial = digest(cert)
    assert "*-E  [crate, pass]" in lines[1]
    lines = run("replay", "verify.py", [source,cert],0)
    payload = json.loads(cert.read_bytes())
    print("root", payload["tree"]["linear"], "sha256", initial)
    source.write_text("# reordered\n" + "\n".join(original.splitlines()[i] for i in (2,1,0,3)))
    run("equivalent statement", "verify.py",[source,cert],0)
    source.write_text(original.replace("Open * Receipt","Receipt * Open"))
    run("changed target", "verify.py",[source,cert],2)
    source.write_text(original)
    forged = tmp / "forged.json"
    payload["tree"]["children"][0]["linear"] = ["pass"]
    forged.write_text(json.dumps(payload))
    run("changed subtree", "verify.py",[source,forged],2)
    payload = json.loads(cert.read_bytes())
    payload["term"] = payload["term"].replace("ticket))","pass))")
    forged.write_text(json.dumps(payload))
    run("changed term", "verify.py",[source,forged],2)
    forged.write_text(cert.read_text().replace('"kind": "proof"', '"kind": "proof", "kind": "proof"'))
    run("duplicate key", "verify.py",[source,forged],2)
    forged.write_text("[]")
    run("wrong JSON shape","verify.py",[source,forged],2)
    forged.write_text("{")
    run("truncated JSON","verify.py",[source,forged],2)

    for label,program in [
        ("same resource twice","linear x : Ticket; goal Ticket * Ticket;\nproof (pair x x);"),
        ("free variable","goal 1; proof alien;"),
        ("unused initial","linear unused : T; goal 1; proof unit;"),
        ("unused local","goal A -o 1; proof (fun x A unit);"),
        ("duplicate local","linear t : A * A; goal A; proof (split t x x x);"),
        ("malformed","goal (One;")]:
        source.write_text(program)
        run(label,"ledger.py",["check",source,"-o",cert],2)
        assert digest(cert) == initial
    source.write_text(original)
    run("same output path","ledger.py",["check",source,"-o",source],2)
    assert source.read_text() == original
    run("search exhausted", "ledger.py",["solve",root/"examples/production.once","--work","4","-o",cert],3)
    assert digest(cert) == initial
    run("bad depth","ledger.py",["solve",source,"--depth","65","-o",cert],2)
    run("bad work","ledger.py",["solve",source,"--work","0","-o",cert],2)
    assert digest(cert) == initial
    run("bounded success", "ledger.py",["solve",root/"examples/production.once","-o",cert],0)
    run("search replay", "verify.py",[root/"examples/production.once",cert],0)
    source.write_text("goal 1;")
    run("minimum work","ledger.py",["solve",source,"--depth","0","--work","1","-o",cert],0)
    source.write_text("linear missing : A -o B; goal B;")
    lines = run("negative weight","ledger.py",["solve",source,"--depth","0","--work","1","-o",cert],1)
    assert "库存 -1，目标 0" in lines[-1]
    run("refutation replay","verify.py",[source,cert],0)
    payload = json.loads(cert.read_bytes())
    payload["goal_weight"] = False
    forged.write_text(json.dumps(payload))
    run("boolean for integer","verify.py",[source,forged],2)
    print("PASS")
