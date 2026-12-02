from pathlib import Path
import json, subprocess, sys
app = sys.argv[1]
def call(name, *args):
    p = subprocess.run([sys.executable, "-B", app, name, *args], capture_output=True)
    result = json.loads(p.stdout)
    return p.returncode, result
code, result = call("stacked.k")
assert code == 0 and result["state"]["needles"] == {}
assert [v["line"] for v in result["loops"]] == [4,5,6,9]
assert set(result["loops"][-1]["parents"]) == {1,2,3}
assert result["loops"][-1]["end"] == {"line":11,"reason":"drop"}
code, result = call("skew.k")
assert code == 1 and result["error"]["line"] == 6 and result["state"]["needles"] == {"b1":[1]}
code, result = call("carrierless.k")
assert code == 0 and result["loops"][0]["end"] == {"line":6,"reason":"drop"}
print("stacked, skew, carrierless match hand trace")
# Legal UTF-8 comment text includes U+2028. Only U+000A delimits a physical knitout line.
Path("within-comment.k").write_bytes(";!knitout-2\n;;Carriers: A\ntuck + f0 A ; pasted note\u2028drop f0\n".encode())
code, result = call("within-comment.k")
print(json.dumps({"split_comment": {"code": code, "through": result["through"], "held": result["state"]["needles"]}}))
Path("empty-header.k").write_text(";!knitout-2\n;;Carriers: A,,B\ntuck + f0 A\n")
code, result = call("empty-header.k")
print(json.dumps({"empty_header": {"code": code, "error": result["error"]}}))
