#!/usr/bin/env python3
"""Offline camera-trap survey audit. Run python station.py --help."""
import argparse
import csv
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from occasion import analyze, cell_dict, duration_days
from station_io import InputError, load_data, load_settings


def write_csv(path, headers, records):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build(folder, target, settings_path=None):
    config = load_settings(settings_path or folder / "settings.json")
    cells, ledger = analyze(config, *load_data(folder))
    if target.exists():
        raise InputError(f"destination {target} already exists; choose a new output directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    sites = sorted({site for site, _ in cells})
    n = config["occasions"]
    with TemporaryDirectory(dir=target.parent, prefix=".occasion-") as staging:
        out = Path(staging) / "results"
        out.mkdir()
        write_json(out / "settings.json", config)
        for name, get_value in [
                ("history", lambda c: c.value), ("station_days", lambda c: duration_days(c.union)),
                ("device_days", lambda c: duration_days(c.devices))]:
            fields = ["locationID"] + [f"O{i+1}" for i in range(n)]
            data = [dict(zip(fields, [site]+[get_value(cells[site, i]) for i in range(n)]))
                    for site in sites]
            write_csv(out / f"{name}.csv", fields, data)
        record_fields = ("locationID occasion observationID observations_row deploymentID eventID "
                         "eventStart eventEnd observationLevel observationType scientificName disposition").split()
        write_csv(out / "observations-audit.csv", record_fields, ledger)
        anomalies = [r for r in ledger if r["disposition"] in
                     ("unknown_deployment", "timestamp_issue", "outside_deployment", "during_outage")]
        write_csv(out / "exceptions.csv", record_fields, anomalies)
        with (out / "cells.jsonl").open("w", encoding="utf-8") as handle:
            for cell in cells.values():
                handle.write(json.dumps(cell_dict(cell), ensure_ascii=False) + "\n")
        out.rename(target)
    return len(sites), n, len(ledger), len(anomalies)


def explain(folder, site, number):
    with (folder / "cells.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            cell = json.loads(line)
            if cell["locationID"] == site and cell["occasion"] == number:
                print(json.dumps(cell, ensure_ascii=False, indent=2))
                return
    raise InputError(f"no cell for location {site!r}, occasion {number}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build Camtrap DP station detection histories and effort.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("build", help="rebuild a reproducible result directory")
    run.add_argument("folder", type=Path, help="deployments.csv, observations.csv, settings.json and optional outages.csv")
    run.add_argument("output", type=Path)
    run.add_argument("--settings", type=Path, help="use an alternative settings JSON")
    view = commands.add_parser("explain", help="show one saved cell with timings and source rows")
    view.add_argument("output", type=Path)
    view.add_argument("station")
    view.add_argument("occasion", type=int)
    args = parser.parse_args(argv)
    try:
        if args.command == "explain":
            explain(args.output, args.station, args.occasion)
        else:
            s, n, obs, issues = build(args.folder, args.output, args.settings)
            print(f"{s} stations × {n} occasions; {obs} observation rows; {issues} exceptions.")
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
