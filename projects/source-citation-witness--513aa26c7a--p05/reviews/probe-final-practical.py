"""Run from project root. Git computes both IDs independently."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def git(*args, data=None):
    return subprocess.check_output(["git", *args], input=data).decode().strip()

with TemporaryDirectory() as scratch:
    root = Path(scratch)
    target = root / "s.txt"
    # Empty second line, one exact 1 MiB line, 4096 short lines, and a
    # 17 MiB line make boundary and whole-file validation observable.
    body = b"k\r\n\n" + b"x"*(1048576-1) + b"\n" + (b"q\n"*4096) + b"y"*(17*1024*1024) + "\n終".encode()
    def check(span, expected, faulty=b""):
        target.write_bytes(body+faulty)
        oid = git("hash-object", str(target))
        tree = git("hash-object", "-t", "tree", "--stdin", data=b"100644 s.txt\0"+bytes.fromhex(oid))
        swh = f"swh:1:cnt:{oid};anchor=swh:1:dir:{tree};path=/s.txt;lines={span}"
        p = subprocess.run([sys.executable,"-B","witness.py",root,swh],capture_output=True)
        doc = json.loads(p.stdout)
        line = doc["lines"]
        assert doc["anchor"]["status"] == doc["content"]["status"] == "match"
        assert line["status"] == expected
        print(span, "file bytes",target.stat().st_size, "exit",p.returncode, line["status"],
              "available",line.get("available"),"excerpt rows",len(line["excerpt"]), "limit size",line.get("selected_bytes"))
        return line
    assert check("2","valid")["excerpt"][0]["text"] == ""
    assert len(check("3","valid")["excerpt"][0]["text"]) == 1048575
    assert len(check("4-4099","valid")["excerpt"]) == 4096
    assert check("3-4099","excerpt_limit")["selected_bytes"] == 1056768
    assert check("4101","valid")["excerpt"][0]["text"] == "終"
    check("1","non_utf8",b"\xf0\x9f")
    check("1","binary_nul",b"\0")
