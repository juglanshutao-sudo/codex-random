"""Measure each nondominated witness and compare structural vs physical verification."""
import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import atlas

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "evidence" / "v3-replay-study.json"


def check_cli(path, *options):
    proc = subprocess.run([sys.executable, "-B", str(HERE/"atlas.py"), "verify", str(path), *options],
                          capture_output=True, text=True)
    return {"exit": proc.returncode, "result": json.loads(proc.stdout) if proc.returncode == 0
            else proc.stderr.strip().splitlines()[-1]}


def run():
    report = {"witnesses": {}, "receipt_checks": {}, "limit_checks": {}}
    for case in ["counterexample", "fibonacci8", "canterbury-first8"]:
        doc = atlas.read_certificate(HERE / "evidence" / f"{case}-certificate.json")
        measurements = []
        for height, cost in doc["pareto"]:
            observed = atlas.replay_witness(doc, height)
            if observed["witness"]["written"] != cost:
                raise ValueError("budget optimum disagrees with physical measurement")
            measurements.append(observed)
        report["witnesses"][case] = measurements
    with TemporaryDirectory(prefix="atlas-audit-") as temp:
        path = Path(temp) / "receipt.json"
        doc = atlas.analyze([1, 1, 2, 5], 2)
        doc["disk"] = atlas.disk_verify(doc)
        forged = copy.deepcopy(doc)
        for name in ["sequential", "shortest"]:
            forged["disk"][name]["sha256"] = "0" * 64
        forged["disk"]["expected_sha256"] = "0" * 64
        for name, receipt in [("genuine", doc), ("three_agreeing_false_digests", forged)]:
            path.write_text(json.dumps(receipt))
            report["receipt_checks"][name] = {"structural": check_cli(path),
                                              "physical": check_cli(path, "--replay-disk")}
        path.write_text(json.dumps(doc))
        for cap in [41, 42]:
            report["limit_checks"][str(cap)] = check_cli(path, "--replay-disk", "--max-replay-bytes", str(cap))
    return json.dumps(report, indent=2) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the recorded study")
    args = parser.parse_args()
    observed = run()
    if args.check:
        if observed != SNAPSHOT.read_text():
            raise SystemExit("mismatch in V3 replay study")
        print("match 9 Pareto witness replays, 4 receipt checks and 2 byte-limit cases")
    else:
        print(observed, end="")
