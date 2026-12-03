"""Mask actual NOAA slots in copies. Compare station-removal reports with full CLI reruns."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "examples/noaa"
A, B, C = "USW00014732", "USW00094728", "USW00094789"
ROSTER = (A, B, C)
MASK = {A:[25,26,27,28,29], B:[26,27,28,29], C:[26,28,29]}


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def run_experiment():
    sources = {entry["url"].split("/")[-1]:entry for entry in json.loads((REAL/"sources.json").read_text())}
    raw_slots, fingerprints, experiments = [], [], []
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        cwd = Path(temp)
        coverage = cwd / "coverage.csv"
        with coverage.open("w", encoding="ascii") as handle:
            handle.write("station,element,start,end\n")
            for station in ROSTER:
                for element in ("PRCP","TMAX"):
                    start = "26" if (station,element) == (C,"PRCP") else "25"
                    handle.write(f"{station},{element},2024-02-{start},2024-02-29\n")
        altered = []
        for station, days in MASK.items():
            source = REAL / (station+".dly")
            original = source.read_bytes()
            original_sha = hashlib.sha256(original).hexdigest()
            assert original_sha == sources[source.name]["sample_sha256"]
            lines = original.splitlines(keepends=True)
            n, = [i for i, line in enumerate(lines) if line[11:21] == b"202402PRCP"]
            line = bytearray(lines[n])
            for day in days:
                offset = 21 + 8*(day-1)
                old = bytes(line[offset:offset+8])
                assert int(old[:5]) != -9999 and old[6:7] == b" "
                line[offset:offset+5] = b"-9999"
                raw_slots.append({"station":station, "line":n+1, "date":f"2024-02-{day}",
                                  "original_slot":old.decode(), "masked_slot":line[offset:offset+8].decode()})
            lines[n] = bytes(line)
            path = cwd / source.name
            path.write_bytes(b"".join(lines))
            altered.append(path)
            fingerprints.append({"name":source.name, "source_sha256":original_sha,
                                 "masked_sha256":hashlib.sha256(path.read_bytes()).hexdigest()})

        def cli(name, files, min_days, selected=(), sensitivity=False):
            out = cwd / name
            cmd = [sys.executable,"-B",str(ROOT/"station_silence.py"),*map(str,files),"--element","PRCP",
                   "--element","TMAX","--coverage",str(coverage),"--start","2024-02-25","--end","2024-02-29",
                   "--min-stations","2","--min-days",str(min_days),"--out",str(out)]
            for station in selected:
                cmd.extend(("--station",station))
            if sensitivity:
                cmd.append("--leave-one-out")
            subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True)
            return out

        original = cli("original", sorted(REAL.glob("*.dly")), 1, sensitivity=True)
        assert rows(original/"events.jsonl") == rows(original/"station_sensitivity.jsonl") == []

        for min_days in (1,2,3):
            base = cli(f"all-{min_days}",altered,min_days,sensitivity=True)
            event, = rows(base/"events.jsonl")
            sensitivity, = rows(base/"station_sensitivity.jsonl")
            assert (event["element"],event["start"],event["end"],event["left_boundary"],event["right_boundary"]) == (
                "PRCP","2024-02-26","2024-02-29","unknown_coverage","window_edge")
            for result in sensitivity["station_removals"]:
                removed = result["removed"]
                if removed == C:
                    expected = ("unchanged", 4)
                    only, = result["fragments"]
                    assert (only["left_boundary"], only["right_boundary"]) == ("observed_break","window_edge")
                else:
                    expected = {1:("split",3), 2:("shortened",2), 3:("disappeared",0)}[min_days]
                    assert [(f["start"],f["end"]) for f in result["fragments"]] == [
                        ("2024-02-26","2024-02-26"),("2024-02-28","2024-02-29")]
                assert (result["outcome"],result["reported_days"]) == expected
                kept = [s for s in ROSTER if s != removed]
                rerun = cli(f"minus-{removed}-{min_days}",altered,min_days,selected=kept)
                counterfactual = rows(rerun/"events.jsonl")
                fragments = [f for f in result["fragments"] if f["reportable"]]
                keys = ("start","end","days","left_boundary","right_boundary","duration_kind")
                assert [[e[k] for k in keys] for e in counterfactual] == [[f[k] for k in keys] for f in fragments]
            experiments.append({"min_days":min_days, "parent":event, "sensitivity":sensitivity})

    return {"experiment":"controlled masking of selected observed PRCP slots in NOAA copies",
            "window":["2024-02-25","2024-02-29"], "coverage_change":"C PRCP expected only from 2024-02-26",
            "station_roles":{"A":A,"B":B,"C":C}, "fingerprints":fingerprints, "masked_slots":raw_slots,
            "original_event_count":0, "independent_full_cli_removals":9, "experiments":experiments}


if __name__ == "__main__":
    print(json.dumps(run_experiment(), indent=2))
