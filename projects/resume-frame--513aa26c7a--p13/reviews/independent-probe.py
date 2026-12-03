"""Black-box CLI probes. Run from the project root with Python 3."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

I = lambda n: {"int": n}
V = lambda n: {"var": n}
P = lambda a, x: {"perform": [a, x]}
R = lambda k, x: {"resume": [k, x]}
A = lambda x, y: {"add": [x, y]}
L = lambda n, x, y: {"let": [n, x, y]}
H = lambda body, ret, **ops: {"handle": {"body": body, "return": ["r", ret], "ops": ops}}

def cli(*args):
    return subprocess.run([sys.executable, "-B", "resume_frame.py", *map(str, args)], capture_output=True, text=True)

with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    source = d / "program.json"
    archive = d / "archive.json"

    def check(label, prog, expected):
        source.write_text(json.dumps(prog))
        out = cli("run", source, "--export", archive)
        obj = json.loads(out.stdout)
        obs = obj["value"] if "value" in obj else (obj["error"]["kind"], obj["error"]["path"])
        assert obs == expected and out.returncode == int(isinstance(expected, tuple)), (label, obs, expected)
        playback = cli("replay", archive)
        assert playback.returncode == 0
        print(label, "=>", obs, "|", playback.stdout.strip())
        return obj["trace"]

    # The operation handler's own after-resume code must see the returned handler result.
    inner = H(A(P("ask", I(2)), P("bump", I(3))), A(V("r"), I(5)),
              bump=["p", "k", A(R("k", A(V("p"), I(1))), I(7))])
    top = H(inner, A(V("r"), I(11)), ask=["p", "k", A(R("k", A(V("p"), I(1))), I(13))])
    tr = check("forward/bump/post-return", top, 43)
    for e in tr:
        print(json.dumps(e, ensure_ascii=False, sort_keys=True))
    captures = {e["handle"]: [f["id"] for f in e["captured"]] for e in tr if e["event"] == "perform"}
    assert all(e["restored"] == captures[e["handle"]] for e in tr if e["event"] == "resume")
    # Nonlocal resumption of a captured outer handle from a nested handler's clause.
    nested = H(P("x", I(1)), A(V("r"), I(2)), x=["v", "outer",
               H(P("y", I(3)), A(V("r"), I(100)), y=["v","inner", A(R("outer", V("v")), I(6))])])
    check("outer handle across inner clause (inner aborts)", nested, 11)
    for offset in range(-2, 3):
        for after in range(4):
            body = L("v", P("read", I(offset)), A(V("v"), P("read", V("v"))))
            policy = H(body, A(V("r"), I(after)), read=["q", "k", R("k", A(V("q"), I(8)))])
            check(f"two reads offset={offset} return={after}", policy, 2*offset+24+after)
    name = "a~/b"
    check("duplicate after resumed normal return", H(P(name, I(5)), V("r"),
          **{name: ["q","k", A(R("k", V("q")), R("k", I(1)))]}),
          ("used-handle", "/handle/ops/a~0~1b/2/add/1"))
    check("caller return clause cannot handle its own operation", H(I(7), P("x", V("r")),
          x=["v","k",R("k",V("v"))]), ("unhandled-effect","/handle/return/1"))
    content = json.loads(archive.read_text())
    content["result"]["trace"] = []
    archive.write_text(json.dumps(content))
    out = cli("replay", archive)
    print("modified trace", out.returncode, out.stderr.strip())
    assert out.returncode == 2
    # A second local filename for the source must not destroy the editable program.
    source.write_text(json.dumps(I(9)))
    alias = d / "alias.json"
    os.link(source, alias)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    out = cli("run", source, "--export", alias)
    after = hashlib.sha256(source.read_bytes()).hexdigest()
    print("hard-link export", {"exit": out.returncode, "source_preserved": before == after,
                               "source_keys": list(json.loads(source.read_text())), "stderr":out.stderr.strip()})
