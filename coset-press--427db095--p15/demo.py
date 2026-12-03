"""Rebuild the self-contained walkthrough and check its tables against explicit group actions."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from oracle import check_action, TRIANGLE, SQUARE, SYMPY_S4

ROOT = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    out = p.parse_args().directory.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def cli(*args):
        result = subprocess.run([sys.executable, "-B", str(ROOT/"press.py"), *args], check=True,
                                text=True, capture_output=True)
        return result.stdout

    cases = [("triangle", "triangle", TRIANGLE, []), ("regular", "triangle", TRIANGLE, ["--subgroup"]),
             ("square", "square", SQUARE, []), ("sympy-s4", "sympy-s4", SYMPY_S4, []),
             ("partial", "free", None, ["--limit", "4"])]
    reports = {}
    for name, src, permutations, options in cases:
        archive = out/(name + ".json")
        cli("build", ROOT/"examples"/(src + ".pres"), "--out", archive, *options,
            *(["--dot", out/"triangle.dot"] if name == "triangle" else []))
        a = json.loads(archive.read_text())
        reports[name] = {"verification": cli("verify", archive).strip(),
                         "index": a["index"], "first_unknown": a["first_unknown"]}
        if permutations:
            reports[name]["concrete_action"] = check_action(a, permutations)
    tri = out/"triangle.json"
    walkthrough = (cli("show", tri) + "\n" + cli("trace", tri) + "\n"
                   + "walk tst\n" + cli("walk", tri, "tst") + "\n"
                   + "partial, walk XX\n" + cli("walk", out/"partial.json", "XX"))
    (out/"walkthrough.txt").write_text(walkthrough, encoding="utf-8")
    (out/"step9.json").write_text(cli("replay", tri, "--step", "9"), encoding="utf-8")
    (out/"step10.json").write_text(cli("replay", tri, "--step", "10"), encoding="utf-8")
    (out/"merge-proof.json").write_text(cli("explain", tri, "10"), encoding="utf-8")
    (out/"merge-ancestry.json").write_text(cli("explain", tri, "10", "--ancestry"), encoding="utf-8")
    report = json.dumps(reports, ensure_ascii=False, indent=2) + "\n"
    (out/"oracle-report.json").write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
