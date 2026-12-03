"""Large-file CLI check against real Git object IDs and a small in-memory oracle."""
import argparse
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import tracemalloc

from excerpt import LineExcerpt
from v0_oracle import git
from verify import invoke
from witness import inspect


def small_vectors():
    rng = random.Random(513)
    count = 0
    for _ in range(300):
        text = "".join(rng.choice(["x", "雨", "\r", "\n", "\n"]) for _ in range(rng.randrange(80)))
        data = text.encode()
        lines = text.split("\n")
        if lines[-1] == "":
            lines.pop()
        start = rng.randint(1, len(lines) + 2)
        end = rng.randint(start, len(lines) + 3)
        stream = LineExcerpt((start, end))
        pos = 0
        while pos < len(data):
            step = rng.randrange(1, 8)
            stream.feed(data[pos:pos + step])
            pos += step
        got = stream.report()
        assert got["available"] == len(lines)
        if end <= len(lines):
            assert got["status"] == "valid"
            assert got["excerpt"] == [{"number": n, "text": lines[n-1]} for n in range(start, end+1)]
        else:
            assert got["status"] == "out_of_bounds" and got["excerpt"] == []
        count += 1
    stream = LineExcerpt((1, 4097))
    stream.feed(b"\n" * 4097)
    assert stream.report()["status"] == "excerpt_limit"
    print("random UTF-8/CR/LF vectors", count, "seed 513; 4097 empty lines -> excerpt_limit")


def large_export(baseline=None):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root / "measurements.txt"
        with source.open("wb") as f:
            block = (b"x" * 1023 + b"\n") * 1024
            for _ in range(32):
                f.write(block)
            # First UTF-8 byte is at 256 KiB - 1 from the last block boundary.
            f.write(b"y" * (256 * 1024 - 1))
            f.write("数\n实测\r\n末行".encode())
        git(root, "init", "-q", "--object-format=sha1")
        git(root, "add", "--", source.name)
        tree = git(root, "write-tree").decode().strip()
        blob = git(root, "hash-object", source.name).decode().strip()
        shutil.rmtree(root / ".git")
        prefix = f"swh:1:cnt:{blob};anchor=swh:1:dir:{tree};path=/{source.name};lines="
        cite = prefix + "32770-32771"
        receipt = invoke(root, cite, 0)
        assert receipt["lines"]["excerpt"] == [
            {"number": 32770, "text": "实测\r"}, {"number": 32771, "text": "末行"}]
        assert receipt["lines"]["available"] == 32771
        print("file bytes", source.stat().st_size, "Git dir", tree, "Git cnt", blob)
        if baseline:
            run = subprocess.run([sys.executable, "-B", baseline, root, cite], capture_output=True, check=False)
            old = json.loads(run.stdout)
            assert run.returncode == 1 and old["lines"]["status"] == "text_size_limit"
            print("V2 same input:", old["verdict"], old["lines"])
        print("V3 same input:", receipt["verdict"], json.dumps(receipt["lines"], ensure_ascii=False))
        tracemalloc.start()
        assert inspect(root, cite) == receipt
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print("peak Python allocated bytes during one-file verification", peak)
        assert peak < 8 * 1024 * 1024
        for span, expected in [("32772", "out_of_bounds"), ("1-1025", "excerpt_limit")]:
            lines = invoke(root, prefix + span, 1)["lines"]
            assert lines["status"] == expected and not lines["excerpt"]
            print(span, lines)
        # A small selection cannot be certified as textual if a later byte
        # invalidates the file. Include a truncated UTF-8 sequence at EOF.
        for suffix, expected in [(b"\0", "binary_nul"), (b"\xe6", "non_utf8")]:
            size = source.stat().st_size
            with source.open("ab") as f:
                f.write(suffix)
            changed = invoke(root, prefix + "1", 1)
            assert changed["content"]["status"] == "mismatch"
            assert changed["lines"]["status"] == expected and not changed["lines"]["excerpt"]
            print("suffix", suffix.hex(), "after selected line ->", expected)
            with source.open("rb+") as f:
                f.truncate(size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", help="optional V2 witness.py to compare on the identical export")
    args = parser.parse_args()
    small_vectors()
    large_export(args.baseline)
