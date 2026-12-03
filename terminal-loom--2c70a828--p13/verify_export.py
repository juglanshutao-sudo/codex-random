"""Replay V1 review fault, including a genuine post-first-rename failure."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from run import main


def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        raw, trace = root / "raw", root / "trace"
        raw.write_bytes(b"KEEP")
        trace.mkdir()
        cmd = ["--source", "HELLO", "--out", str(raw), "--trace", str(trace)]
        proc = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("run.py")), *cmd], capture_output=True)
        assert proc.returncode == 2 and raw.read_bytes() == b"KEEP" and trace.is_dir()
        trace.rmdir()
        trace.write_bytes(b"OLD TRACE")
        results = {"directory_rejected": True}
        for existing in (True, False):
            if not existing:
                raw.unlink()
            real_replace = os.replace
            def replace(source, target):
                if target == trace:
                    assert raw.read_bytes() == b"HELLO"
                    raise OSError("injected second rename failure")
                return real_replace(source, target)

            with patch("publish.os.replace", replace), redirect_stderr(StringIO()):
                assert main(cmd) == 2
            assert (raw.read_bytes() == b"KEEP" if existing else not raw.exists())
            assert trace.read_bytes() == b"OLD TRACE"
            assert not list(root.glob(".loom-*"))
            results["restored_existing" if existing else "removed_new"] = True
        with redirect_stdout(StringIO()):
            assert main(cmd) == 0
        events = [json.loads(line) for line in trace.read_text().splitlines()]
        assert raw.read_bytes() == b"HELLO" == b"".join(bytes.fromhex(e["emitted"]) for e in events)
        results["successful_retry_hex"] = raw.read_bytes().hex()
        return results


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
