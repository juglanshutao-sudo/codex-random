"""Run the frozen 288-condition correctness experiment; retain every result."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from window_courier import __version__
from window_courier.bundle import canonical, json_bytes, write_bundle
from window_courier.config import Config
from window_courier.oracle import check
from window_courier.simulation import simulate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "evidence/recovery")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output / "matrix.csv").exists():
        parser.error("matrix.csv exists; choose a fresh output directory")
    payload = bytes((i*73+19)%256 for i in range(1537))
    profiles = {
        "clean": dict(delay_max=3, timeout=25),
        "impaired": dict(data_loss=.2, ack_loss=.2, duplicate=.25, corrupt=.05, delay_max=9, timeout=25),
        "aggressive_rto": dict(data_loss=.2, ack_loss=.2, duplicate=.25, corrupt=.05, delay_max=9, timeout=3),
    }
    rows, failures = [], []
    started = time.perf_counter()
    for chunk in (17, 64):
        for bits in (2, 3, 4):
            for window in (1, (1 << bits)//2):
                for seed in range(8):
                    for name, profile in profiles.items():
                        cfg = Config(seq_bits=bits, window=window, chunk_size=chunk, seed=seed, **profile)
                        result = simulate(payload, cfg)
                        verdict = check(payload, result.recovered, result.events, result.stats)
                        row = {"case": len(rows)+1, "profile": name, "chunk_size": chunk, "seq_bits": bits,
                               "window": window, "seed": seed, "oracle_ok": verdict["ok"]}
                        row.update(result.stats)
                        row["decision_sha256"] = hashlib.sha256(canonical(result.decisions).encode()).hexdigest()
                        rows.append(row)
                        if not verdict["ok"]:
                            failures.append({"case": row["case"], "config": cfg.to_dict(), "verdict": verdict})
                            if len(failures) <= 10:
                                write_bundle(args.output/f"failure-{row['case']:03d}", payload, result)
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    (args.output/"matrix.csv").write_text(out.getvalue(), encoding="utf-8")
    groups = {}
    for name in profiles:
        chosen = [row for row in rows if row["profile"] == name]
        groups[name] = {"cases": len(chosen), "passed": sum(row["oracle_ok"] for row in chosen),
                       "completion_ticks_min": min(row["completion_tick"] or 0 for row in chosen),
                       "completion_ticks_max": max(row["completion_tick"] or 0 for row in chosen),
                       "retransmissions_total": sum(row["retransmissions"] for row in chosen),
                       "max_receiver_buffer": max(row["max_receiver_buffer"] for row in chosen)}
    summary = {"schema": "window-courier-matrix-v1", "software_version": __version__,
               "cases": len(rows), "passed": sum(row["oracle_ok"] for row in rows), "failed": len(failures),
               "source_sha256": hashlib.sha256(payload).hexdigest(),
               "frozen_protocol_sha256": hashlib.sha256((ROOT/"docs/experiment-protocol.md").read_bytes()).hexdigest(),
               "matrix_sha256": hashlib.sha256(out.getvalue().encode()).hexdigest(),
               "python": platform.python_version(), "platform": platform.platform(),
               "elapsed_seconds": round(time.perf_counter()-started, 6), "profiles": groups, "failures": failures}
    (args.output/"matrix-summary.json").write_bytes(json_bytes(summary))
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
