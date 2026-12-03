"""Reproduce the review cases from a fresh working directory and verify physical offsets."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "review"
INPUT = ROOT / "examples" / "tooltip.tmx"


def run(folder, *args, ok=True):
    proc = subprocess.run([sys.executable, "-B", str(ROOT / "stitches.py"), *map(str, args)],
                          cwd=folder, capture_output=True, text=True)
    if ok and proc.returncode:
        raise RuntimeError(proc.stderr)
    return proc


def main():
    raw = INPUT.read_bytes()
    before = [json.loads(x) for x in (EVIDENCE / "v1-before.jsonl").read_text().splitlines()]
    expected = ["difference", "pass", "pass", "difference", "review"]
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        folder = Path(folder)
        for name, options in (("v2-after.jsonl", []), ("v3-locations.jsonl", ["--locations"]),
                              ("v3-locations.csv", ["--format", "csv", "--locations"])):
            run(folder, INPUT, *options, "-o", name)
            assert (folder/name).read_bytes() == (EVIDENCE/name).read_bytes(), name
        rows = [json.loads(x) for x in (folder/"v3-locations.jsonl").read_text().splitlines()]
        with (folder/"v3-locations.csv").open(newline="") as file:
            csv_rows = list(csv.DictReader(file))
        assert [r["status"] for r in rows] == expected and len(csv_rows) == len(rows)
        checked_codes = 0
        summary = []
        for old, row, csv_row in zip(before, rows, csv_rows):
            assert json.loads(csv_row["findings"]) == row["findings"]
            assert old["tuid"] == row["tuid"] and old["target_lang"] == row["target_lang"]
            for side in ("source", "target"):
                for code in row[side+"_codes"]:
                    point = code["location"]
                    spelling = "<" + code["tag"]
                    assert raw[point["byte"]:].startswith(spelling.encode())
                    assert raw.decode().splitlines()[point["line"]-1][point["column"]-1:].startswith(spelling)
                    checked_codes += 1
            summary.append(dict(tuid=row["tuid"], target=row["target_lang"], before=old["status"],
                                after=row["status"], findings=[f["code"] for f in row["findings"]]))
        bad = folder / "truncated.tmx"
        bad.write_bytes(raw[:-8])
        prior = folder / "handoff.jsonl"
        prior.write_text("previous report")
        failure = run(folder, bad, "--locations", "-o", prior, ok=False)
        assert failure.returncode == 2 and prior.read_text() == "previous report"
    print(json.dumps(dict(input_sha256=hashlib.sha256(raw).hexdigest(), rows=summary,
                          located_code_occurrences=checked_codes, identical_exports=3,
                          truncated_exit=failure.returncode, prior_output_preserved=True),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
