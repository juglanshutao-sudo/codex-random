"""Optional external parser cross-check. Give the path to the published adif-io 0.6.1 wheel."""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SHA256 = "faae716959dadd288943a57ce54e507daf94d44e48bb3de0e7d90948df3610d3"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    wheel = parser.parse_args().wheel
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != SHA256:
        parser.error("wheel SHA-256 differs from the published adif-io 0.6.1 wheel")
    sys.path[:0] = [str(wheel.resolve()), str(ROOT)]
    import adif_io
    from adi import read
    from stitch import time_window

    print("adif-io 0.6.1 wheel SHA-256:", SHA256)
    for name in ("samples/spec-wn4azy.adi", "samples/field.adi", "samples/shack.adi",
                 "evidence/initial/merged.adi", "evidence/adjudicated/merged.adi",
                 "evidence/interval-checked/merged.adi", "evidence/interval-explicit/merged.adi"):
        path = ROOT/name
        # Supply original bytes decoded as ASCII; universal newline conversion would change lengths.
        other, _ = adif_io.read_from_string(path.read_bytes().decode("ascii"))
        here = read(path).records
        if len(here) != len(other):
            raise RuntimeError(f"record counts differ for {name}")
        missing, different = [], []
        for index, (own, external) in enumerate(zip(here,other), 1):
            for key, field in own.items():
                if key not in external:
                    missing.append(f"{index}/{key}")
                elif field.value != external[key]:
                    different.append(f"{index}/{key}")
        print(f"{name}: {len(other)} records; omitted by adif-io: {missing}; differing values: {different}")
        if "interval-" in name:
            print("  call    QSO Stitch seconds | adif-io.time_off minus time_on (s)")
            for rec, qso in zip(here, other):
                local = time_window(rec)["duration_seconds"]
                external = int((adif_io.time_off(qso) - adif_io.time_on(qso)).total_seconds())
                print(f"  {qso['CALL']:<7} {local:>6} | {external}")

if __name__ == "__main__":
    main()
