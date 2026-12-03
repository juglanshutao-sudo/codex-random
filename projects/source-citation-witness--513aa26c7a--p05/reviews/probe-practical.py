"""Run from a checkout of the reviewed project. Uses a separate temporary Git index."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def run(*args, **kw):
    return subprocess.run(args, capture_output=True, **kw)

def inspect(root, citation, outfile):
    result = run(sys.executable, "-B", "witness.py", root, citation)
    outfile.write_bytes(result.stdout)
    doc = json.loads(outfile.read_bytes())
    row = [result.returncode, doc["verdict"], doc.get("error")]
    for key in ("anchor", "path", "content", "lines"):
        row.append(doc.get(key, {}).get("status"))
    print(json.dumps([citation, row, doc.get("lines", {}).get("excerpt"), doc.get("declarations")], ensure_ascii=False))
    return row

with tempfile.TemporaryDirectory() as scratch:
    work = Path(scratch)
    root = work / "source"
    root.mkdir()
    outside = work / "outside"
    outside.mkdir()
    (outside / "file").write_text("PRIVATE\n")
    (root / "d").mkdir()
    exe = root / "d" / "x;y"
    exe.write_bytes("一\r\ntwo\nlast".encode())
    exe.chmod(0o755)
    (root / "d.c").write_text("prefix")
    (root / "link").symlink_to("../outside")
    repo = work / "repo"
    run("git", "init", "-q", "--bare", repo).check_returncode()
    args = ["git", "--git-dir", repo, "--work-tree", root]
    run(*args, "add", "-A").check_returncode()
    target = run(*args, "hash-object", exe).stdout.decode().strip()
    tree = run(*args, "write-tree").stdout.decode().strip()
    raw = f"swh:1:cnt:{target};anchor=swh:1:dir:{tree};path=/d/x%3By;lines=1-3"
    out = work / "receipt.json"
    assert inspect(root, raw, out)[0] == 0
    assert json.loads(out.read_bytes())["lines"]["excerpt"][-1]["text"] == "last"
    assert inspect(root, raw.replace("1-3", "4"), out)[-1] == "out_of_bounds"
    assert inspect(root, raw.replace("/d/x%3By", "/link/file"), out)[4] == "symlink_component"
    assert "PRIVATE" not in out.read_text()
    assert inspect(root, raw.replace("/d/x%3By", "/%2e%2e/file"), out)[2] == "invalid_path"
    inspect(root, raw + ";visit=typo", out)
    exe.chmod(0o644)
    assert inspect(root, raw, out)[3:7] == ["mismatch", "found", "match", "valid"]
    exe.rename(root / "new")
    assert inspect(root, raw, out)[4] == "missing"
    assert json.loads(out.read_bytes())["content"]["matching_paths"] == ["/new"]
    exe.write_bytes(b"\0changed\n")
    assert inspect(root, raw, out)[3:7] == ["mismatch", "found", "mismatch", "binary_nul"]
