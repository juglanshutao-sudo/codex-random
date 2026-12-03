"""Verify and inspect a Trigger Folio exchange on the receiving machine."""
import argparse
import csv
import io
import json
from pathlib import Path

from exchange import digest, seal


def open_window(directory, cfg=None, dat=None):
    report = json.loads((directory/"window.json").read_bytes())
    if not isinstance(report, dict) or report.get("format") != "trigger-folio/3":
        raise ValueError("no supported exchange digest; re-export the original CFG/DAT with V3")
    if report.get("metadata_sha256") != seal(report):
        raise ValueError("window.json metadata SHA-256 mismatch")
    waveform = (directory/"waveform.csv").read_bytes()
    hashes = report["sha256"]
    if hashes["waveform.csv"] != digest(waveform):
        raise ValueError("waveform.csv SHA-256 mismatch")
    for key, path in (("cfg", cfg), ("dat", dat)):
        if path is not None and hashes[key] != digest(path.read_bytes()):
            raise ValueError(f"{key} SHA-256 mismatch")
    source = io.StringIO(waveform.decode("utf-8"), newline="")
    reader = csv.DictReader(source, strict=True)
    rows = list(reader)
    if len(rows) != report["selected_count"]:
        raise ValueError("window.json and waveform.csv disagree on sample count")
    return report, rows


def inspect(report, rows, sample):
    selected = rows[:8] if sample is None else [r for r in rows if int(r["sample"]) == sample]
    if sample is not None and not selected:
        raise ValueError(f"sample {sample} is outside the exported rows")
    print(f"Verified | {report['station']} | {report['chosen_basis']} | {len(rows)} samples | "
          f"{len(report['edges'])} observed edges | {len(report['analog_exceptions'])} flagged analog values")
    for r in selected:
        channels = []
        for c in report["analog"]:
            key = c["key"]
            value = r[key] or "∅"
            channels.append(f"{key}/{c['name']}={value} {c['unit']} [{r[key+'_raw']}, {r[key+'_quality']}]")
        for c in report["digital"]:
            channels.append(f"{c['key']}/{c['name']}={r[c['key']]}")
        print(f"#{r['sample']}  {r['time_ms_exact']} ms  " + "  ".join(channels))
    shown = {int(r["sample"]) for r in selected}
    for e in report["edges"]:
        if e["sample"] in shown:
            print(f"  #{e['sample']} {e['name']} {e['before']} → {e['after']}  "
                  f"({e['from_time_ms_exact']}, {e['time_ms_exact']}] ms")
    if sample is None and len(rows) > len(selected):
        print(f"Showing the first {len(selected)} rows; select a row with --sample N.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--cfg", type=Path, help="also verify these original CFG bytes")
    p.add_argument("--dat", type=Path, help="also verify these original DAT bytes")
    p.add_argument("--sample", type=int, help="inspect a particular original sample number")
    args = p.parse_args()
    try:
        report, rows = open_window(args.directory, args.cfg, args.dat)
        inspect(report, rows, args.sample)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as e:
        p.exit(2, f"Trigger Folio: {e}\n")


if __name__ == "__main__":
    main()
