#!/usr/bin/env python3
"""Record a complete observed order for one auditable local file-processing session."""
import argparse
import hashlib
import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path


def record(source):
    spans = {}
    ready = threading.Event()
    done = threading.Event()

    @contextmanager
    def span(name):
        begin = time.monotonic_ns()
        try:
            yield
        finally:
            spans[name] = [begin, time.monotonic_ns()]

    def monitor():
        with span("监测窗口"):
            ready.set()
            done.wait()

    observer = threading.Thread(target=monitor)
    observer.start()
    ready.wait()
    try:
        with span("读入文件"):
            raw = source.read_bytes()
        with span("解析模型"):
            count = len(json.loads(raw)["events"])
        with span("计算摘要"):
            digest = hashlib.sha256(raw).hexdigest()
    finally:
        done.set()
        observer.join()
    names = sorted(spans, key=lambda name: spans[name][0])
    edges = [[a, b] for a in names for b in names if spans[a][1] < spans[b][0]]
    metadata = {"source": source.name, "events_in_source": count, "sha256": digest,
                "clock": "monotonic_ns", "observed_spans": spans}
    return metadata, {"events": names, "edges": edges}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="保存 trace.json 和 model.json 的目录")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    raw, model = record(Path(__file__).with_name("print-proof.json"))
    for name, data in [("trace", raw), ("model", model)]:
        (args.output / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
