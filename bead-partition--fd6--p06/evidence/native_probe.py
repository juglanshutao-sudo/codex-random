"""Run two real GROMACS readers on derived static groups; print a JSON receipt."""
import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(argv, cwd=None, expected=0):
    p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=65)
    if p.returncode != expected:
        raise RuntimeError(f"{argv!r}: exit {p.returncode}: {p.stderr}")
    return p


def reread(path):
    lines = path.read_text().splitlines()
    return lines[0].strip("[] "), [int(t) for line in lines[1:] for t in line.split()]


def probe(gmx):
    exe = str(Path(shutil.which(gmx) or gmx).resolve())
    version = run([exe, "--version"]).stdout
    report = {"gromacs": next(line.split(":", 1)[1].strip() for line in version.splitlines()
                              if line.startswith("GROMACS version:")), "cases": []}
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        gro = tmp / "grid.gro"
        ndx = tmp / "groups.ndx"
        n = 513
        universe = set(range(1, n + 1))
        rng = random.Random(61306)
        left, right = ({i for i in universe if rng.random() < p} for p in (0.36, 0.64))
        gro.write_text("\n".join(["Granular material lattice", str(n), *(
            f"{1:5d}{'BEAD':<5}{'Q':>5}{i:5d}{i*.01:8.3f}{0.:8.3f}{0.:8.3f}" for i in range(1, n + 1)),
            "10 10 10", ""]))
        ndx.write_text("[ Left ]\n" + " ".join(map(str, sorted(left, reverse=True))) +
                       "\n[ Right ]\n" + " ".join(map(str, sorted(right, reverse=True))) + "\n")
        cases = [("Unassigned", "~(A | B)", ROOT / "examples/beads.ndx", ROOT / "examples/beads.gro", {3, 6, 7}),
                 ("Empty", "A - A", ROOT / "examples/beads.ndx", ROOT / "examples/beads.gro", set()),
                 ("Difference", "Left ^ Right", ndx, gro, left ^ right),
                 ("Gap", "~(Left | Right)", ndx, gro, universe - left - right)]
        for name, expr, source, frame, oracle in cases:
            candidate = tmp / f"{name}.ndx"
            args = [sys.executable, ROOT / "beads.py", "derive", source, "--gro", frame, "--expr", expr,
                    "--name", name, "--out", candidate, "--verify-with-gmx", exe]
            receipt = json.loads(run(args).stdout)["export"]
            assert receipt["native_verification"]["ordered_ids_verified"] == len(oracle)
            assert reread(candidate) == (name, sorted(oracle))
            row = {"name": name, "expression": expr, "members": len(oracle), "sha256": receipt["sha256"],
                   "make_ndx_name_and_ids": "match"}
            result = tmp / f"selected-{name}.ndx"
            command = [exe, "select", "-s", frame, "-n", candidate, "-select", "group 0", "-on", result]
            if oracle:
                run(command, cwd=d)
                assert reread(result) == (name, sorted(oracle))
                row.update(select_name_and_ids="match", select_sha256=hashlib.sha256(result.read_bytes()).hexdigest())
            else:
                rejected = run(command, cwd=d, expected=1)
                assert "never matches any atoms" in rejected.stderr and not result.exists()
                row.update(select_exit=1, select_diagnostic="Selection 'group 0' never matches any atoms.")
            report["cases"].append(row)

        bad = tmp / "not-published.ndx"
        args = [sys.executable, ROOT / "beads.py", "derive", ndx, "--gro", gro, "--expr", "Left",
                "--name", "Left band", "--out", bad, "--verify-with-gmx", exe]
        result = run(args, expected=2)
        assert "changed group name 'Left band' to 'Left'" in result.stderr
        assert not bad.exists()
        report["whitespace_name_control"] = {"exit": result.returncode, "diagnostic": result.stderr.strip(),
                                             "destination_created": bad.exists()}
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gmx", default="gmx", help="GROMACS 2025.2 executable or command name")
    print(json.dumps(probe(parser.parse_args().gmx), indent=2))
