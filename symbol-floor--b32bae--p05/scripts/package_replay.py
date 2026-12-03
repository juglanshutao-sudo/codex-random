"""Build two real binary packages' staging trees and compare floor reports with dpkg."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(cwd, *args, check=True):
    return subprocess.run(args, cwd=cwd, env=dict(os.environ, LC_ALL="C"),
                          text=True, capture_output=True, check=check)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", action="store_true", help="measure V1 single-file workflow")
    p.add_argument("--reports", type=Path, help="write JSON and text result copies here")
    p.add_argument("--cli", type=Path, default=ROOT / "floor.py", help="CLI revision to run")
    args = p.parse_args()
    cli = [sys.executable, "-B", str(args.cli.resolve())]
    print("python", sys.version.split()[0])
    print(run(ROOT, "dpkg-query", "-W", "binutils", "dpkg-dev", "gcc", "liblzma5", "zlib1g").stdout.strip())
    arch = run(ROOT, "dpkg", "--print-architecture").stdout.strip()
    print("architecture", arch)
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        (d / "tables.symbols").write_text('#include "xz.symbols"\n#include "zlib.symbols"\n')
        for pkg, name in (("liblzma5", "xz"), ("zlib1g", "zlib")):
            table = Path(f"/var/lib/dpkg/info/{pkg}:{arch}.symbols")
            shutil.copy(table, d / f"{name}.symbols")
            print(table.name, "SHA256", hashlib.sha256(table.read_bytes()).hexdigest())
        oracles = {}
        for side in ["old", "next"]:
            stage = d / side
            package = stage / "debian/floor-replay"
            package.mkdir(parents=True)
            shutil.copy(ROOT / "fixtures/zlib/control", stage/"debian/control")
            # The two plugins deliberately share a basename.
            binaries = ["usr/lib/codec/plugin.so", "usr/lib/archive/plugin.so", "usr/lib/archive/info.so"]
            for idx, target in enumerate(binaries):
                output = package / target
                output.parent.mkdir(parents=True, exist_ok=True)
                source = ROOT / ("fixtures/zlib/consumer.c" if idx == 0 else "fixtures/package/xz.c")
                flags = ["-DUSE_FREE"] if side == "next" and idx == 1 else []
                run(stage, "cc", "-shared", "-nostdlib", "-fPIC", *flags, source, "-o", output,
                    "-lz" if idx == 0 else "-l:liblzma.so.5")
            (package / "usr/alias.so").symlink_to("lib/archive/plugin.so")
            (package / "usr/readme").write_text("packaged text\n")
            oracle = run(stage, "dpkg-shlibdeps", "-O", *["debian/floor-replay/" + b for b in binaries])
            print(side, "dpkg-shlibdeps", oracle.stdout.strip(), oracle.stderr.strip())
            oracles[side] = set(oracle.stdout.strip().removeprefix("shlibs:Depends=").split(", "))
            manifest = d / f"{side}.refs.json"
            if args.baseline:
                probe = run(stage, *cli, "extract-package", "debian/floor-replay", check=False)
                print(side, "extract-package baseline status", probe.returncode)
                refs = []
                for b in binaries:
                    refs.extend(json.loads(run(stage, *cli, "extract", package/b, "--label", b).stdout))
                manifest.write_text(json.dumps(refs))
                print(side, "manual extract invocations", len(binaries), "explicit merges", 1)
            else:
                result = run(stage, *cli, "extract-package", "debian/floor-replay", "-o", manifest)
                print(side, "extract-package invocations 1", result.stderr.strip())
            refs = json.loads(manifest.read_text())
            assert {r["binary"] for r in refs} == set(binaries)
            (d/f"{side}.json").write_text(json.dumps(dict(name=side, architecture=arch,
                snapshot="tables.symbols", manifest=manifest.name, build_floors={})))
        run(d, *cli, "compare", "old.json", "next.json", "--json", "package.json", "--text", "package.txt")
        data = json.loads((d/"package.json").read_text())
        for side, key in [("old","L"),("next","R")]:
            cell = data["cells"][data["actual"][key]]
            assert cell["status"] == "complete"
            assert {p["depends"] for p in cell["packages"].values()} == oracles[side]
            print(side, "package equality MATCH")
        winner, = data["cells"][data["actual"]["R"]]["packages"]["liblzma5"]["symbol_witnesses"]
        assert winner["reference"]["binary"] == binaries[1] and winner["reference"]["symbol"] == "lzma_filters_free"
        print("new liblzma5 witness", winner["reference"]["binary"], winner["reference"]["symbol"], winner["source"])
        assert run(d, *cli, "render", "package.json").stdout == (d/"package.txt").read_text()
        print("reopen MATCH")
        if args.reports:
            args.reports.mkdir(parents=True, exist_ok=True)
            for name in ("package.json", "package.txt", "old.refs.json", "next.refs.json"):
                shutil.copy(d/name, args.reports/name)


if __name__ == "__main__":
    main()
