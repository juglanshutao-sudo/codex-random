"""End-to-end checks. All mutations and Git operations use disposable trees."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from v0_oracle import git

HERE = Path(__file__).resolve().parent
CITATION = (HERE / "example/citation.txt").read_text().strip()


def invoke(root, citation, code):
    run = subprocess.run([sys.executable, "-B", HERE / "witness.py", root, citation],
                         capture_output=True, timeout=20)
    assert run.returncode == code, (run.returncode, run.stdout, run.stderr)
    return json.loads(run.stdout)


def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp, "source")
        shutil.copytree(HERE / "example/source", root)
        target = root / "src/median.py"
        original = target.read_bytes()
        def components(label, citation, code, statuses):
            r = invoke(root, citation, code)
            got = [r[k]["status"] for k in ("anchor", "path", "content", "lines")]
            assert got == statuses.split(), (label, got)
            print(label, "|", *got)
            return r

        r = components("published", CITATION, 0, "match found match valid")
        assert r == json.loads((HERE / "example/receipt.json").read_text())
        assert r["lines"]["excerpt"][1] == {"number": 7, "text": '        raise ValueError("样本为空")'}
        target.write_bytes(original + b"#\n")
        components("append", CITATION, 1, "mismatch found mismatch valid")
        target.write_bytes(original)
        target.chmod(0o755)
        components("chmod", CITATION, 1, "mismatch found match valid")
        target.chmod(0o644)
        target.rename(target.with_suffix(".bak"))
        moved = components("move", CITATION, 1, "mismatch missing unavailable unavailable")
        assert moved["content"]["matching_paths"] == ["/src/median.bak"]
        target.with_suffix(".bak").rename(target)
        components("line 12", CITATION.replace("6-8", "12"), 1, "match found match out_of_bounds")
        target.write_bytes(b"\xff\xfe")
        components("opaque bytes", CITATION, 1, "mismatch found mismatch non_utf8")
        target.write_bytes(b"\x00data\n")
        components("NUL", CITATION, 1, "mismatch found mismatch binary_nul")
        target.write_bytes(original)

        # The target behind this link is outside the export. No bytes there may
        # enter either the tree hash or the receipt when walking through the link.
        outside = Path(tmp, "outside")
        outside.mkdir()
        secret = outside / "median.py"
        secret.write_text("first")
        (root / "pointer").symlink_to(outside)
        link_cite = CITATION.replace("/src/", "/pointer/")
        a = components("via link", link_cite, 1, "mismatch symlink_component unavailable unavailable")
        secret.write_text("second")
        assert a == invoke(root, link_cite, 1)
        (root / "pointer").unlink()

        for suffix, expected in [
                (";lines=1", "invalid_qualifier"), (";bytes=0", "unsupported_qualifier")]:
            assert invoke(root, CITATION + suffix, 2)["error"] == expected
        for unsafe in ["/%2e%2e/outside", "/src/%00name", "relative", "/src//x", "/src/%ZZ"]:
            assert invoke(root, CITATION.replace("/src/median.py", unsafe), 2)["error"] == "invalid_path"
        for kind in ("rev", "snp", "rel"):
            assert invoke(root, CITATION.replace(":dir:", f":{kind}:"), 2)["error"] == "unsupported_anchor"
        (root / ".gitmodules").write_text("")
        assert invoke(root, CITATION, 2)["error"] == "unsupported_submodule"
        (root / ".gitmodules").unlink()
        print("syntax / unsupported profiles OK")
        os.mkfifo(root / "blocked")
        assert invoke(root, CITATION, 2)["error"] == "unsupported_entry"
        (root / "blocked").unlink()

        # A clean export made from a mixed-mode repo with raw, non-UTF8 names.
        git(root, "init", "-q", "--object-format=sha1")
        os.rename(os.fsencode(target), os.fsencode(root) + b"/src/\xff;file")
        (root / "src.c").write_bytes(b"\n")
        (root / "src.c").chmod(0o755)
        (root / "jump").symlink_to("src.c")
        git(root, "add", "-f", "--", ".")
        anchor = git(root, "write-tree").decode().strip()
        blob = git(root, "hash-object", "--stdin", data=original).decode().strip()
        link_blob = git(root, "hash-object", "--stdin", data=b"src.c").decode().strip()
        shutil.rmtree(root / ".git")
        complex_cite = f"swh:1:cnt:{blob};anchor=swh:1:dir:{anchor};path=/src/%FF%3Bfile;lines=7"
        r = components("Git mixed-mode fixture", complex_cite, 0, "match found match valid")
        assert r["path"]["requested"] == "/src/%FF%3Bfile"
        link_cite = complex_cite.replace(blob, link_blob).replace("/src/%FF%3Bfile", "/jump").replace("lines=7", "lines=1")
        link = components("link leaf", link_cite, 0, "match found match valid")
        assert link["lines"]["excerpt"] == [{"number": 1, "text": "src.c"}]
        print("Git mixed-mode oracle dir", anchor)


if __name__ == "__main__":
    check()
