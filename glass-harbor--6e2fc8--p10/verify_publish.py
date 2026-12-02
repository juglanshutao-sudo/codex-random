"""Exercise stale outputs, unrelated files, collision, and commit interruption."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from publish import INDEX, transaction


def emit(dest, names):
    with transaction(dest) as stage:
        for name, data in names.items():
            (stage / name).write_bytes(data)


def state(dest):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir() if p.is_file()}


def main():
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d)
        (dest / "my-take.wav").write_bytes(b"private rehearsal")
        three = {"01.wav": b"A", "02.wav": b"B", "03.wav": b"C", "parts.pdf": b"three"}
        emit(dest, three)
        one = {"01.wav": b"A2", "parts.pdf": b"one"}
        emit(dest, one)
        assert set(state(dest)) == {"01.wav", "parts.pdf", INDEX, "my-take.wav"}
        assert (dest / "my-take.wav").read_bytes() == b"private rehearsal"
        before = state(dest)
        true_replace = os.replace
        def fail_second_new_scene(src, dst):
            if Path(src).name == "02.wav":
                raise OSError("injected write failure")
            true_replace(src, dst)
        try:
            with patch("publish.os.replace", fail_second_new_scene):
                emit(dest, three)
        except OSError as e:
            assert "injected" in str(e)
        else:
            raise AssertionError("missing injected failure")
        assert state(dest) == before and len(list(dest.iterdir())) == len(before)
        # Kill a child midway through publication, then recover on the next call.
        pid = os.fork()
        if pid == 0:
            def interrupt(src, dst):
                if Path(src).name == "02.wav":
                    os._exit(71)
                true_replace(src, dst)
            with patch("publish.os.replace", interrupt):
                emit(dest, three)
            os._exit(1)
        _, status = os.waitpid(pid, 0)
        assert os.waitstatus_to_exitcode(status) == 71
        emit(dest, one)
        assert state(dest) == before and len(list(dest.iterdir())) == len(before)
        (dest / "01.wav").write_bytes(b"hand-edited")
        before = state(dest)
        try:
            emit(dest, three)
        except ValueError as e:
            assert "differs" in str(e)
        else:
            raise AssertionError("overwrote a manual edit")
        assert state(dest) == before
        print("3 -> 1 stale cleanup, unrelated file preservation, injected failure rollback, process-kill recovery, manual edit protection: OK")


if __name__ == "__main__":
    main()
