"""CLI regressions use only disposable copies, including hard links and dangling paths."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from outputs import save
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parent


def cli(*args, code):
    result = subprocess.run([sys.executable, "-B", str(ROOT / "duet.py"), *args],
                            text=True, capture_output=True)
    assert result.returncode == code, (args, result.stdout, result.stderr)
    return result.stdout


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        book, start = root / "book", root / "start"
        book.write_bytes((ROOT / "examples/arithmetic.rules.json").read_bytes())
        start.write_bytes((ROOT / "examples/join.net.json").read_bytes())
        inputs = [p.read_bytes() for p in (book,start)]
        trace, final = root / "trace", root / "final"
        trace.write_bytes(b"existing trace")
        run = ("run",book,start)
        alias, hard, relative = root / "alias", root / "hard", root / "nest/../trace"
        (root / "nest").mkdir()
        alias.symlink_to(trace)
        os.link(trace, hard)
        for left, right in ((trace,trace), (trace,alias), (trace,hard), (trace,relative)):
            cli(*run,"--trace",left,"--save-net",right,code=2)
            assert trace.read_bytes() == b"existing trace" and hard.samefile(trace)
        for p in (book,start):
            hard.unlink()
            os.link(p, hard)
            alias.unlink()
            alias.symlink_to(p)
            for source_alias in (p, alias, hard):
                cli(*run,"--trace",trace,"--save-net",source_alias,code=2)
                assert trace.read_bytes() == b"existing trace"
                assert inputs == [f.read_bytes() for f in (book,start)]
        print("CLI rejects 4 output/output aliases and 6 input/output collisions, bytes intact")
        broken = root / "dangling"
        broken.symlink_to(root / "missing")
        for bad in (broken,root / "missing/subfile",root / "nest"):
            cli(*run,"--trace",trace,"--save-net",bad,code=2)
            assert trace.read_bytes() == b"existing trace"
        cli(*run,"--pick","wrong","pair","--trace",trace,code=2)
        assert trace.read_bytes() == b"existing trace"
        print("dangling link, missing parent, directory and invalid execution leave earlier output intact")
        # Interrupt precisely after publishing file one. Check both replace and create cases.
        replace = os.replace
        for exists in (True, False):
            if not exists:
                trace.unlink()
            final.write_bytes(b"existing final")
            def fail_on_second(src, dst):
                if dst == final and Path(src).name == "new":
                    raise OSError("injected failure before second publication")
                replace(src, dst)
            try:
                with patch("outputs.os.replace", side_effect=fail_on_second):
                    save([book,start], [(trace, {"a":1}), (final, {"b":2})])
            except OSError as exc:
                assert "injected failure" in str(exc)
            else:
                raise AssertionError("injection did not run")
            assert trace.exists() == exists and final.read_bytes() == b"existing final"
            if exists:
                assert trace.read_bytes() == b"existing trace"
            assert not list(root.glob(".port-duet-*"))
        print("injected second-publication failure rolls back changed and newly created first output")
        cli(*run,"--schedule","last","--trace",trace,"--save-net",final,code=0)
        assert "replay verified" in cli("replay",trace,code=0)
        assert json.loads(cli("inspect",book,final,code=0))["outputs"] == {"sum":3}
        assert inputs == [p.read_bytes() for p in (book,start)]
        print("valid two-file save/reopen/replay: sum 3, original inputs intact")
        jobs = [(ROOT / "examples/join.net.json", "last"),
                (ROOT / "examples/copy-erase.net.json", "first")] * 4
        def save_both(job):
            net, schedule = job
            cli("run", book, net, "--schedule", schedule, "--trace", trace, "--save-net", final, code=0)
        with ThreadPoolExecutor(max_workers=4) as workers:
            list(workers.map(save_both, jobs))
        assert json.loads(trace.read_text())["final"] == json.loads(final.read_text())
        cli("replay", trace, code=0)
        print("8 concurrent Linux CLI writers shared two destinations; final trace matches final net")
        print("PASS")


if __name__ == "__main__":
    main()
