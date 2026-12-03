"""Exercise disaster diagnosis and targeted recovery in a disposable 256-message archive."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SIZE = 8192


def run(*argv, expected=0):
    cmd = [sys.executable, str(ROOT / "spool.py"), *map(str, argv)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if expected != p.returncode:
        raise RuntimeError(f"expected exit {expected}, got {p.returncode}: {p.stdout}{p.stderr}")
    return (p.stdout or p.stderr).strip()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        source, folder = work / "original.mbox", work / "box"
        expected = {}
        starts = []
        with source.open("wb") as stream:
            for i in range(1, 257):
                starts.append(stream.tell())
                title = f"Subject: Archive card {i}\r\n\r\n".encode()
                body = f"From drawer {i}\n".encode() + b"x" * SIZE
                if i < 256:
                    body += b"\r\n"
                expected[i] = title + body
                envelope = f"From clerk-{i} Sat Mar 14 09:00:00 2026\n".encode()
                stream.write(envelope + title + b">" + body)
        trusted = digest(source.read_bytes())
        print(run("split", source, folder))
        original_manifest = (folder / "manifest.json").read_bytes()
        (folder / "000193.eml").unlink()
        (folder / "000007.eml").write_bytes(b"edited")
        (folder / "notes.eml").write_bytes(b"extra")
        report = json.loads(run("audit", folder, "--against", source, "--json", expected=1))
        assert [r["ordinal"] for r in report["issues"]] == [7, 193]
        assert report["verified_messages"] == 254 and report["original"]["status"] == "verified"
        print("audit: verified 254/256; changed=7; missing=193; extra=notes.eml; original=verified")

        for ordinal, selector, value in [(1, "--offset", 0), (192, "--offset", starts[192] - 1),
                                         (193, "--offset", starts[192]), (193, "--message", 193),
                                         (256, "--offset", source.stat().st_size - 1)]:
            dest = work / f"recovered-{ordinal}-{selector}.eml"
            run("recover", folder, source, dest, selector, value, "--source-sha256", trusted)
            assert dest.read_bytes() == expected[ordinal]
            print(f"{selector} {value} -> {ordinal:06d}.eml | offset={starts[ordinal-1]} | "
                  f"bytes={len(expected[ordinal])} | SHA-256 {digest(dest.read_bytes())}")

        # Same target bytes at the same offset, but a change elsewhere in the source.
        wrong = work / "other.mbox"
        wrong.write_bytes(source.read_bytes().replace(b"drawer 1\n", b"drawer A\n", 1))
        spare = work / "spare.eml"
        msg = run("recover", folder, wrong, spare, "--message", 193, expected=1)
        assert "original differs" in msg and not spare.exists()
        known = work / "known.eml"
        known.write_bytes(b"retained")
        msg = run("recover", folder, source, known, "--message", 193, expected=1)
        assert "output exists" in msg and known.read_bytes() == b"retained"
        assert (folder / "manifest.json").read_bytes() == original_manifest
        assert not (folder / "000193.eml").exists() and (folder / "000007.eml").read_bytes() == b"edited"
        assert digest(source.read_bytes()) == trusted
        print("wrong original rejected; existing output preserved; source, manifest and damaged files untouched")


if __name__ == "__main__":
    main()
