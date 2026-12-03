"""Reproduce long-tail memory/volume measurements and the failure/cleanup scenarios."""
import hashlib
import io
import json
import platform
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tracemalloc

from nfc import StreamNFC, tables
from spill import SpillNFCWriter


class Digest:
    def __init__(self):
        self.hash = hashlib.sha256()

    def write(self, buf):
        self.hash.update(buf)
        return len(buf)


def measure(marks, disk):
    step = "\u0305\u0323" * 256
    h = Digest()
    expected = hashlib.sha256(("Ḅ" + "\u0323" * (marks // 2 - 1) + "\u0305" * (marks // 2)).encode()).hexdigest()
    start = time.perf_counter()
    tracemalloc.start()
    if disk:
        with SpillNFCWriter(h, 256) as writer:
            writer.feed("B")
            for _ in range(marks // len(step)):
                writer.feed(step)
            writer.finish()
            metrics = dict(peak_ram_marks=writer.runs.max_in_memory, spilled_segments=writer.runs.spills,
                           scratch_payload_bytes=writer.runs.disk_bytes, peak_pending=writer.peak_pending)
    else:
        stream = StreamNFC()
        h.write(stream.feed("B").encode())
        for _ in range(marks // len(step)):
            h.write(stream.feed(step).encode())
        h.write(stream.finish().encode())
        metrics = dict(peak_pending=stream.peak_pending)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    actual = h.hash.hexdigest()
    if actual != expected:
        raise AssertionError((marks, disk, actual, expected))
    return dict(backend="spill" if disk else "memory", marks=marks, chunk_marks=len(step),
                python_peak_bytes=peak, wall_with_tracemalloc_s=time.perf_counter()-start,
                expected_sha256=expected, output_sha256=actual, **metrics)


def fault_tests():
    class PartialSink(io.BytesIO):
        def write(self, buf):
            return super().write(buf[:2])

    class BrokenSink:
        def write(self, buf):
            raise OSError("simulated downstream write failure")

    with tempfile.TemporaryDirectory() as tmp:
        partial = PartialSink()
        with SpillNFCWriter(partial, 0, tmp) as w:
            w.feed("A\u0301𐀀")
            w.finish()
        if partial.getvalue() != "Á𐀀".encode():
            raise AssertionError("short writes")
        with SpillNFCWriter(BrokenSink(), 1, tmp) as w:
            w.feed("A\u0316\u0334\u0315")
            files = list(w.runs.buckets.values())
            try:
                w.finish()
            except OSError:
                if not w.closed or not all(f.closed for f in files):
                    raise AssertionError("fd leak")
            else:
                raise AssertionError("write failure ignored")
        with SpillNFCWriter(io.BytesIO(), 0, tmp) as w:
            w.feed("B\u0316")
            handle = next(iter(w.runs.buckets.values()))
        if not handle.closed:
            raise AssertionError("early exit leak")
        w = SpillNFCWriter(io.BytesIO(), 0, tmp + "/missing")
        try:
            w.feed("B\u0301")
        except OSError:
            if not w.closed:
                raise AssertionError("failed temporary storage remained usable")
        else:
            raise AssertionError("storage error ignored")
    return ["partial output writes completed", "downstream failure closed bucket descriptors",
            "early exit closed bucket descriptors", "unavailable temp directory closed writer"]


def cli_pipeline():
    command = [sys.executable, "-B", str(Path(__file__).resolve().parent / "splice.py"),
               "normalize", "--spill-after", "256", "--read-size", "17"]
    text = "B" + "\u0305\u0323" * 131072 + "/각"
    reference = ("Ḅ" + "\u0323" * 131071 + "\u0305" * 131072 + "/각").encode()
    proc = subprocess.run(command, input=text.encode(), capture_output=True)
    if proc.returncode or proc.stdout != reference:
        raise AssertionError(("CLI long tail", proc.returncode, proc.stderr))
    invalid = subprocess.run(command, input=text.encode()[:524289] + b"\xf0", capture_output=True)
    if invalid.returncode != 2 or invalid.stdout or b"Traceback" in invalid.stderr:
        raise AssertionError(("truncated tail", invalid))
    return dict(input_bytes=len(text.encode()), read_size=17, output_bytes=len(proc.stdout),
                output_sha256=hashlib.sha256(proc.stdout).hexdigest(),
                invalid_exit_code=invalid.returncode, invalid_emitted_bytes=len(invalid.stdout))


if __name__ == "__main__":
    tables()  # Exclude the shared UCD from both peak measurements.
    print(json.dumps(dict(python=platform.python_version(), platform=platform.platform(),
                          limit=256, failure_paths=fault_tests(), cli=cli_pipeline(), rows=[
                              measure(marks, disk) for marks in (16384, 65536, 262144)
                              for disk in (False, True)
                          ]), indent=2))
