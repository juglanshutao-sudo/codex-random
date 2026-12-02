"""Compare two CLI output modes and V1/V2 storage for the same commands."""
from contextlib import redirect_stdout
import gc
import json
import os
from pathlib import Path
import sys
import tempfile
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orchard import load_store, main, save


def measured_run(scenario, path, options):
    gc.collect()
    tracemalloc.start()
    try:
        with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink):
            result = main(["run", str(scenario), "--store", str(path), *options])
        assert result == 0
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def compare(folder):
    scenario = folder / "aliases.orchard"
    lines = ["replicas a b", *(f"add a fruit-{i:03}" for i in range(128)),
             *(f"send a crate-{i:03}" for i in range(256))]
    scenario.write_text("\n".join(lines), encoding="utf-8")
    full, summary = folder / "trace.json", folder / "summary.json"
    full_peak = measured_run(scenario, full, [])
    summary_peak = measured_run(scenario, summary, ["--summary"])
    assert full.read_bytes() == summary.read_bytes()
    archive = json.loads(summary.read_bytes())
    assert len(archive["snapshots"]) == 1
    assert set(archive["messages"].values()) == {0}
    assert set(archive["messages"]) == {f"crate-{i:03}" for i in range(256)}
    world = load_store(summary)
    legacy = folder / "inline.json"
    save(legacy, world.pack())
    assert load_store(legacy).pack() == world.pack()
    old_size, size = legacy.stat().st_size, summary.stat().st_size
    print(sys.version.split()[0], "· 2 replicas, 128 live keys on a, 256 named copies, 385 commands")
    print(f"V1 {old_size:,} bytes | V2 {size:,} bytes | {old_size / size:.1f}x smaller")
    print(f"CLI tracemalloc peak: detailed {full_peak:,} bytes | summary {summary_peak:,} bytes")
    print("PASS byte-identical commits across output modes; both schemas reopen to equal logical state")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("run without -O")
    with tempfile.TemporaryDirectory() as tmp:
        compare(Path(tmp))
