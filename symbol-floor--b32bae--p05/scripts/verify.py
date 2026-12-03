#!/usr/bin/env python3
"""Run fresh dpkg/readelf oracles, including extracting both fresh ELFs through the CLI."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
env = dict(os.environ, CAPTURE_ELF="1", PYTHONDONTWRITEBYTECODE="1", LC_ALL="C")


def run(*cmd):
    return subprocess.run(cmd, cwd=root, env=env, check=True, capture_output=True, text=True).stdout


with tempfile.TemporaryDirectory() as folder:
    out = Path(folder)
    run("sh", "scripts/capture.sh", folder)
    arch = run("dpkg", "--print-architecture").strip()
    for side in ("old", "next"):
        refs = out / f"{side}.refs.json"
        run("python3", "floor.py", "extract", out/f"{side}.so", "-o", refs)
        (out/f"{side}.json").write_text(json.dumps(dict(
            name=side, architecture=arch, snapshot="zlib.symbols",
            manifest=refs.name, build_floors={})))
        imports = json.loads(refs.read_text())
        expected = {"compressBound"} if side == "old" else {"compressBound", "crc32_combine_gen"}
        assert {r["symbol"] for r in imports} == expected and all(r["soname"]=="libz.so.1" for r in imports)
    result = out / "report.json"
    output = run("python3", "floor.py", "compare", out/"old.json", out/"next.json", "--json", result)
    assert output == run("python3", "floor.py", "render", result)
    data = json.loads(result.read_text())
    for s, side in [("L","old"),("R","next")]:
        cell = data["cells"][data["actual"][s]]
        oracle = (out/f"{side}.depends").read_text().strip()
        assert cell["status"] == "complete"
        assert oracle == "shlibs:Depends=" + cell["packages"]["zlib1g"]["depends"]
        print(f"{side}  {oracle}  MATCH")
    print("Saved JSON reopened and rendered byte-for-byte.")
