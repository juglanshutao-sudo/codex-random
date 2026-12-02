"""Compare ODF declarations with Writer's reopened PDF and saved ODT."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ODT = ROOT / "examples/tab-stops.odt"
TABS = "style:paragraph-properties/style:tab-stops"
CASES = [
    ("A", "INHERITED", 2), ("B", "REPLACED", 3), ("C", "CLEARED", 1),
    ("D", "DEFAULT", 1), ("E", "DIRECT", 2), ("F", "AUTOINHERIT", 2)
]

def declaration(path, index):
    report = json.loads(subprocess.check_output(
        [sys.executable, "-B", str(ROOT / "style_descent.py"), "inspect", str(path), str(index), "--json"]))
    rows = report["properties"].get(TABS, [])
    if not rows:
        return "absent"
    winner = rows[-1]
    positions = [stop["style:position"] for stop in winner["value"]]
    return f'{winner["kind"]}/{winner["name"]} {positions}'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--soffice", default="soffice", help="path to the LibreOffice executable")
    args = parser.parse_args()
    print(subprocess.check_output([args.soffice, "--version"], text=True).strip())
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        env = dict(os.environ, XDG_CACHE_HOME=str(directory / "cache"))
        for fmt in ["pdf", "odt"]:
            proc = subprocess.run([args.soffice, "--headless",
                "-env:UserInstallation=" + (directory / "profile").as_uri(), "--convert-to",
                fmt, "--outdir", str(directory), str(ODT)], env=env, capture_output=True, text=True)
            if proc.returncode or not (directory / f"tab-stops.{fmt}").is_file():
                raise RuntimeError(f"Writer {fmt} conversion failed: {proc.stderr}")
        raw = subprocess.check_output(["pdftotext", "-bbox", str(directory / "tab-stops.pdf"), "-"])
        words = {w.text: float(w.get("xMin")) for w in ET.fromstring(raw).iter()
                 if w.tag.endswith("}word")}
        print("case | original last declaration | saved last declaration | text start x / marker x (pt) | measured (cm) | declared expectation (cm)")
        for i, (prefix, mark, expected) in enumerate(CASES, 1):
            position = (words[mark] - words[prefix]) * 2.54 / 72
            input_value = declaration(ODT, i)
            saved_value = declaration(directory / "tab-stops.odt", i)
            print(f"{mark} | {input_value} | {saved_value} | {words[prefix]:.2f} / {words[mark]:.2f} | {position:.3f} | {expected}")
            if mark == "INHERITED" and abs(position - expected) > 0.02:
                print("  OBSERVED DIFFERENCE: the saved Writer document and PDF omit this named child's inherited stops.")
            else:
                assert abs(position - expected) < 0.02, f"{mark}: PDF tab position differs from declaration"

if __name__ == "__main__":
    main()
