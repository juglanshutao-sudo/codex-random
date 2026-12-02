"""Compare our 28 optical endpoints with the archive's hand-aligned punch measurements."""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def comparison(report):
    oracle = sorted(read(ROOT / "samples/measured.csv"),
                    key=lambda row: (row["track"], float(row["first_center_mm"])))
    actual = sorted(read(report / "notes.csv"), key=lambda row: (row["track"], int(row["start_px"])))
    if len(oracle) != len(actual):
        raise ValueError(f"count mismatch: {len(actual)} detected, {len(oracle)} measured")
    results = []
    radius_mm = 1.692 / 2
    for source, note in zip(oracle, actual):
        if source["track"] != note["track"]:
            raise ValueError("track counts differ")
        start = (float(source["first_center_mm"])-radius_mm) * 300/25.4
        stop = (float(source["last_center_mm"])+radius_mm) * 300/25.4
        results.append((note["note"], note["track"], int(note["start_px"])-start,
                        int(note["end_px"])-stop))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    results = comparison(args.report)
    print("note,track,start_error_px,end_error_px")
    for note, lane, a, b in results:
        print(f"{note},{lane},{a:.4f},{b:.4f}")
    errors = [abs(e) for _, _, a, b in results for e in (a, b)]
    print(f"# {len(results)} notes; {len(errors)} endpoints; maximum absolute error "
          f"{max(errors):.4f} px; mean {sum(errors)/len(errors):.4f} px")
    raise SystemExit(max(errors) > 3)
