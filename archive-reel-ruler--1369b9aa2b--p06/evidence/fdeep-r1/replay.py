"""Run the two real Calc round trips; keep their files in a new output directory."""
import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "examples" / "calc-bench.csv"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
GENERAL = "Text - txt - csv (StarCalc):44,34,76,1,,0,false,false"
CSV_FILTER = "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,false,true,false,false,0,false,false"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(args, cwd, expected=0):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)
    if result.returncode != expected:
        raise RuntimeError(f"{args}: exit {result.returncode}, expected {expected}\n"
                           f"{result.stdout}\n{result.stderr}")
    return {"exit": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}


def cells(path):
    """Read the first data row from the actual worksheet and resolve its string table."""
    with zipfile.ZipFile(path) as archive:
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            for item in ET.fromstring(archive.read("xl/sharedStrings.xml")).findall(f"{X}si"):
                strings.append("".join(t.text or "" for t in item.iter(f"{X}t")))
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    result = {}
    for cell in sheet.iter(f"{X}c"):
        address = cell.get("r")
        if address not in ("A2", "E2", "K2"):
            continue
        kind = cell.get("t", "n")
        value = cell.findtext(f"{X}v")
        if kind == "s":
            value = strings[int(value)]
        elif kind == "inlineStr":
            value = "".join(t.text or "" for t in cell.iter(f"{X}t"))
        result[address] = {"type": kind, "literal": value}
    return result


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.reader(file, strict=True))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(out, soffice):
    version = checked([soffice, "--version"], ROOT)["stdout"]
    out.mkdir()  # An existing file or directory, even an empty directory, is never reused.
    ruler = [sys.executable, "-B", ROOT / "ruler.py"]
    wrap = [sys.executable, "-B", ROOT / "calc_handoff.py"]
    bench_hash = digest(BENCH)
    checked([*ruler, BENCH, "-o", "catalog.csv"], out)
    original = out / "catalog.csv"
    catalog_hash = digest(original)
    source = rows(original)
    require(len(source) == 7 and all(len(row) == 20 for row in source), "fixture dimensions changed")
    report = {"host": version, "general_import": GENERAL, "csv_export": CSV_FILTER,
              "bench_sha256": bench_hash, "catalog_sha256": catalog_hash}

    checked([*wrap, "pack", "catalog.csv", "text.xlsx"], out)
    checked([*wrap, "receive", "text.xlsx", "catalog.csv", "text.csv"], out)
    with tempfile.TemporaryDirectory() as scratch:
        temp = Path(scratch)
        host = [soffice, "-env:UserInstallation=" + (temp / "profile").as_uri(), "--headless"]
        checked([*host, "--infilter=" + GENERAL, "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                 "--outdir", temp, original], out)
        shutil.move(temp / "catalog.xlsx", out / "general.xlsx")
        checked([*host, "--convert-to", CSV_FILTER, "--outdir", out, out / "general.xlsx"], out)

    for mode, expected_rc in (("text", 0), ("general", 2)):
        workbook = cells(out / (mode + ".xlsx"))
        returned = rows(out / (mode + ".csv"))
        require(returned[0] == source[0] and len(returned) == len(source) and
                all(len(row) == 20 for row in returned), f"{mode}: unexpected table dimensions")
        literal = [returned[1][n] for n in (0, 4, 10)]
        expected = ["000123", "6.40"] if mode == "text" else ["123", "6.4"]
        require(literal == [*expected, source[1][10]], f"{mode}: unexpected returned literals")
        for ref, value in zip(("A2", "E2", "K2"), literal):
            item = workbook[ref]
            valid_types = ("s", "inlineStr") if mode == "text" or ref == "K2" else ("n",)
            require(item["type"] in valid_types and item["literal"] == value,
                    f"{mode}: unexpected workbook cell {ref}: {item}")
        matches = sum(a == b for row_a, row_b in zip(source[1:], returned[1:])
                      for a, b in zip(row_a, row_b))
        require((matches == 120) == (mode == "text"), f"{mode}: unexpected literal match count")
        receipt = checked([*ruler, "--verify", mode + ".csv", "--against", BENCH], out, expected_rc)
        report[mode] = {"workbook": mode + ".xlsx", "xlsx_cells": workbook, "returned": mode + ".csv",
                        "csv_reel_id_pack_hi_basis": literal, "equal_data_fields_of_120": matches,
                        "original_verifier_against_bench": receipt}

    rejection = checked([*wrap, "receive", "general.xlsx", "catalog.csv", "rejected.csv"], out, 2)
    require(not (out / "rejected.csv").exists(), "rejected workbook published a CSV")
    require(digest(original) == catalog_hash and digest(BENCH) == bench_hash, "baseline input changed")
    report["generic_workbook_receive"] = rejection
    report["baseline_inputs_unchanged"] = True
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{version}\nText: 120/120 literals, verifier exit 0. General: {report['general']['equal_data_fields_of_120']}"
          f"/120 literals, verifier exit 2.\n{out / 'report.json'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_output_dir", type=Path)
    args = parser.parse_args()
    binary = shutil.which(os.environ.get("SOFFICE", "soffice"))
    if not binary:
        parser.exit(2, "LibreOffice soffice is unavailable; spreadsheet round trip was not tested.\n")
    try:
        run(args.new_output_dir.resolve(), binary)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        parser.exit(2, f"Round-trip check failed: {error}\n")
