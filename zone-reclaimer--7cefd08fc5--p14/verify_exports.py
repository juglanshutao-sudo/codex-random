"""Exercise the public export CLI, path aliases and exact browser display payload."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
def run(*args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "zone.py"), *map(str,args)],
                          capture_output=True, text=True)

def check():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "in.json"
        original = (ROOT / "examples/exact-number.json").read_bytes()
        source.write_bytes(original)
        symlink, hardlink = root / "sym", root / "hard"
        symlink.symlink_to(source)
        os.link(source, hardlink)
        for target in (source, symlink, hardlink):
            for flag in ("--json", "--html"):
                res = run("replay", source, flag, target)
                assert res.returncode == 2 and "overlap" in res.stderr
                assert target.read_bytes() == original and source.read_bytes() == original
        out, html = root / "out.json", root / "out.html"
        out.write_text("existing")
        for mode in ("same","symlink","hardlink"):
            if mode == "symlink":
                html.symlink_to(out)
            if mode == "hardlink":
                os.link(out, html)
            res = run("replay", source, "--json", out, "--html", out if mode=="same" else html)
            assert res.returncode == 2 and out.read_text()=="existing"
            html.unlink(missing_ok=True)
        res = run("replay",source,"--json",out,"--html",html)
        assert res.returncode == 0 and json.loads(out.read_text())["events"][1]["result"]["value"]["counter"] == 9007199254740993
        view = json.loads(re.search(r'id="data">(.*?)</script>',html.read_text()).group(1))
        assert "9007199254740993" in view["events"][0]["command"] and "9007199254740993" in view["events"][1]["detail"]
        out.unlink()
        html.unlink()
        for bad in ("1e400","-1e400","NaN","Infinity","-Infinity"):
            source.write_bytes(original.replace(b"9007199254740993",bad.encode()))
            res = run("replay",source,"--json",out,"--html",html)
            assert res.returncode == 2 and "non-finite JSON number" in res.stderr
            assert not out.exists() and not html.exists()
    print("PASS 6 input alias refusals; 3 output collisions; unchanged input and targets")
    print("PASS exact nested integer in JSON, browser command and read text; 5 non-finite spellings refused before export")

if __name__ == "__main__":
    check()
