"""Round-trip a hand-coded set of hard native index records through MakeIndex."""
from pathlib import Path
import subprocess

here = Path(__file__).resolve().parent
cases = {
    "two": ["5", "6"],
    "three": ["5", "6", "7"],
    "mixed": [("(", "i"), "iv", "3", (")", "7")],
    "explicit": [("(textbf", "2"), "4", (")", "8")],
    "ordinary": ["2", ("(", "3"), "4", (")", "7"), "8"],
    "styled": [("(", "2"), ("emph", "4"), (")", "8")],
    "boundary": ["2", ("(", "3"), (")", "4"), "5", "6"],
    "short": [("(", "1"), (")", "2")],
    "duplicate": ["3", "3", ("textbf", "3")],
    'gloss!A"!B@\\textit{A"!B}': ["3"],
}
rows = []
for term, data in cases.items():
    for mark in data:
        encap, page = mark if isinstance(mark, tuple) else ("", mark)
        key = term + ("|" + encap if encap else "")
        rows.append(f"\\indexentry{{{key}}}{{{page}}}")
(here / "kernel.idx").write_text("\n".join(rows) + "\n")
for name, flags in [("default", []), ("no-implicit", ["-r"])]:
    subprocess.run(["makeindex", *flags, "-t", name + ".ilg", "-o", name + ".ind",
                    "kernel.idx"], cwd=here, check=True)
    print((here / (name + ".ind")).read_text())
