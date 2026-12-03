"""Use actual files and process exit codes for the decomposed-word regression."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "spine.py"


def run(work, *args):
    return subprocess.run([sys.executable, str(CLI), *args], cwd=work, capture_output=True, text=True)


def main():
    failures = []
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        legacy_source = "cafe\u0301"
        legacy = {"format": "ordered-mesostic/1", "title": "Old proof", "source_name": "text",
                  "source": legacy_source, "sha256": hashlib.sha256(legacy_source.encode()).hexdigest(),
                  "spine": "F", "rule": 100, "lines": [{"start": 0, "end": 4, "anchor": 2}]}
        (work / "legacy.json").write_text(json.dumps(legacy))
        for action in ("read", "verify"):
            result = run(work, action, "legacy.json")
            print(f"legacy NFD fragment {action}: {result.stderr.strip() or 'accepted'}")
            if result.returncode == 0:
                failures.append(("legacy", action))
        for form in ("NFC", "NFD"):
            for idx, (raw, spine) in enumerate([("café", "f"), ("naïve", "v"),
                                               ("café-au", "u"), ("l’été", "l")]):
                source = unicodedata.normalize(form, raw)
                (work / "text").write_text(source, encoding="utf-8")
                path = f"{form}{idx}.json"
                result = run(work, "compose", "text", spine, path)
                observed = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "no solution"
                print(f"{form} {source!a} / {spine.upper()}: {observed}")
                if result.returncode == 0 or (work / path).exists():
                    failures.append((form, raw, observed))
            source = unicodedata.normalize(form, "café naïve") + "\r\nnight-watch o’clock"
            (work / "text").write_bytes(source.encode())
            path = f"valid-{form}.json"
            assert run(work, "compose", "text", "wo", path).returncode == 0
            score = json.loads((work / path).read_text())
            assert score["sha256"] == hashlib.sha256(source.encode()).hexdigest()
            assert [source[r["start"]:r["end"]] for r in score["lines"]] == ["night-watch", "o’clock"]
            offsets = [r["anchor"] for r in score["lines"]]
            assert offsets == [source.index("w"), source.index("o’clock")]
            verified = run(work, "verify", path, "--source", "text")
            assert verified.returncode == 0 and "L2 C7" in verified.stdout
            print(f"{form} valid compounds at source offsets {offsets}; checksum + CRLF line/column pass")
    if failures:
        sys.exit(f"FAIL {len(failures)} truncated-word matches")
    print("PASS: whole-word boundaries in both normalization forms; original bytes and code-point offsets preserved.")


if __name__ == "__main__":
    main()
