"""Re-run two sealed transfers and construct independent boundary cases."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
CLI = ROOT / "witness.py"
GOOD = ROOT / "fixtures/folio"


def invoke(bag):
    process = subprocess.run([sys.executable, str(CLI), "--json", str(bag)],
                             capture_output=True, text=True, timeout=15)
    report = json.loads(process.stdout)
    assert process.returncode == (0 if report["accepted"] else 1), process.stderr
    return report


def row(algo, name, content):
    digest = hashlib.new(algo, content, usedforsecurity=False).hexdigest()
    return f"{digest}  {name}\n"


def basic(bag, algo="md5"):
    # RFC 8493 §4.1 layout with independently authored replacement payloads.
    (bag / "bagit.txt").write_bytes((GOOD / "bagit.txt").read_bytes())
    image = "data/27613-h/images/q172.pgm"
    ocr = "data/27613-h/images/q172.txt"
    (bag / image).parent.mkdir(parents=True)
    (bag / image).write_bytes(b"P2\n2 1\n1\n0 1\n")
    (bag / ocr).write_bytes(b"plate 172\n")
    manifest = bag / f"manifest-{algo}.txt"
    manifest.write_text("".join(row(algo, p, (bag / p).read_bytes()) for p in (image, ocr)))
    return manifest


def cases():
    for name, report in (("folio", "intact"), ("incoming", "hold")):
        got = invoke(ROOT / "fixtures" / name)
        assert got == json.loads((ROOT / "evidence" / (report + ".json")).read_text())
        print(name, "accepted=" + str(got["accepted"]), "findings=" + str(got["finding_count"]))

    external = ROOT / "fixtures/loc-reference"
    proc = subprocess.run([sys.executable, str(CLI), str(external), "--checks"],
                          check=True, capture_output=True, text=True)
    receipt = json.loads(proc.stdout)
    assert receipt == json.loads((ROOT/"evidence/loc-checks.json").read_text())
    assert receipt["checks"] and all(c["matched"] for c in receipt["checks"])
    for c in receipt["checks"]:
        measured = hashlib.new(c["algorithm"], (external/c["path"]).read_bytes()).hexdigest()
        assert measured == c["actual"] == c["expected"]
    print("LOC bagit-python folio, per-check ledger and independent digest recomputation: PASS")

    def check(label, make, expect=None):
        with tempfile.TemporaryDirectory() as tmp:
            bag = Path(tmp)
            manifest = basic(bag)
            make(bag, manifest)
            result = invoke(bag)
            codes = {finding["code"] for finding in result["findings"]}
            assert result["accepted"] == (expect is None), (label, result)
            assert not expect or expect <= codes, (label, result)
            print(label, "accepted=" + str(result["accepted"]), ",".join(sorted(codes)))

    check("RFC 4.1 structure, image + OCR, MD5", lambda b,m: None)
    def sha1(bag, manifest):
        manifest.unlink()
        payload = sorted(p for p in (bag/"data").rglob("*") if p.is_file())
        (bag/"manifest-sha1.txt").write_text("".join(
            row("sha1", str(p.relative_to(bag)), p.read_bytes()) for p in payload))
    check("legacy SHA-1", sha1)
    check("physically missing", lambda b,m: (b/"data/27613-h/images/q172.txt").unlink(), {"file-missing"})
    check("payload added", lambda b,m: (b/"data/extra").touch(), {"unlisted-payload"})
    check("manifest duplicate", lambda b,m: m.write_text(m.read_text()*2), {"duplicate-path"})
    check("directory reference", lambda b,m: m.write_text(row("md5","data/27613-h",b"")), {"target-not-file"})
    check("tag coverage", lambda b,m: (b/"tagmanifest-sha256.txt").write_text(""), {"unlisted-manifest"})
    check("tag lists tagmanifest", lambda b,m: (b/"tagmanifest-sha256.txt").write_text(
        row("sha256","tagmanifest-sha256.txt",b"")), {"manifest-scope"})
    check("tag lists payload", lambda b,m: (b/"tagmanifest-sha256.txt").write_text(
        row("sha256","data/27613-h/images/q172.txt",b"")), {"manifest-scope"})
    check("payload wrong scope", lambda b,m: m.write_text(row("md5","bagit.txt",b"")), {"manifest-scope"})
    check("dot segment", lambda b,m: m.write_text(row("md5","data/../bagit.txt",b"")), {"path-unsafe"})
    check("absolute path", lambda b,m: m.write_text(row("md5","/bagit.txt",b"")), {"path-unsafe"})
    check("escaped slash", lambda b,m: m.write_text(row("md5","data/a%2fb",b"")), {"path-escape"})
    check("bad digest syntax", lambda b,m: m.write_text("12 data/file\n"), {"manifest-syntax"})
    check("unknown algorithm", lambda b,m: m.rename(b/"manifest-new.txt"), {"unsupported-algorithm"})
    check("unmaterialized profile", lambda b,m: (b/"fetch.txt").touch(), {"fetch-outside-profile"})
    check("declaration missing", lambda b,m: (b/"bagit.txt").unlink(), {"required-file"})
    check("bad metadata", lambda b,m: (b/"bag-info.txt").write_text("orphan\n"), {"metadata-syntax"})
    check("oxum discrepancy", lambda b,m: (b/"bag-info.txt").write_text("Payload-Oxum: 0.0\n"), {"oxum-mismatch"})
    def repeated_info(bag, manifest):
        files = [f for f in (bag/"data").rglob("*") if f.is_file()]
        actual = f"{sum(f.stat().st_size for f in files)}.{len(files)}"
        (bag/"bag-info.txt").write_text(f"Payload-Oxum: {actual}\npAYLOAD-oXUM: {actual}\n")
    check("duplicate mixed-case identical oxum", repeated_info, {"duplicate-oxum"})
    check("permitted repeated external identifiers",
          lambda b,m: (b/"bag-info.txt").write_text("External-Identifier: A\nExternal-Identifier: B\n"))
    check("symlinked directory", lambda b,m: (b/"data/link").symlink_to(b.parent), {"nonregular-entry"})
    check("named pipe", lambda b,m: os.mkfifo(b/"data/pipe"), {"nonregular-entry"})
    def long_tag(bag, manifest):
        with manifest.open("wb") as f:
            f.truncate(8*1024**2 + 1)
    check("tag size budget", long_tag, {"tag-size-limit"})

    def escaped(bag, manifest):
        content = bytes(range(256))*9000
        path = "data/100%25\n\r.pgm"
        (bag / path).write_bytes(content)
        encoded = path.replace("%","%25").replace("\n","%0A").replace("\r","%0d")
        manifest.write_text(manifest.read_text()+row("md5", encoded, content))
        other = []
        for line in manifest.read_text().splitlines():
            name = line.split("  ", 1)[1]
            p = path if "%" in name else name
            other.append(row("sha512",name,(bag/p).read_bytes()))
        (bag/"manifest-sha512.txt").write_text("".join(other).replace("\n","\r"))
    check("three-block payload, encoded CR LF percent, CR-only manifest", escaped)
    def empty(bag, manifest):
        shutil.rmtree(bag/"data")
        (bag/"data").mkdir()
        manifest.write_bytes(b"")
    check("empty materialized bag", empty)


if __name__ == "__main__":
    cases()
