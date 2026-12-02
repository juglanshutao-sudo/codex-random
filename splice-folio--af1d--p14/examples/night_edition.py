"""Replay two editorial variants, export the approved bulletin, and print its source map."""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLI = HERE.parent / "splice.py"


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    archive = directory / "bulletin.folio"

    def call(*args, utf8=False):
        data = subprocess.check_output([sys.executable, str(CLI), str(archive), *map(str, args)])
        if utf8:
            return data
        print("$ splice bulletin.folio", " ".join(map(str, args)).replace(str(HERE) + "/", "examples/"))
        print(data.decode("utf-8"), end="" if data.endswith(b"\n") else "\n")

    call("init", "--file", HERE / "night-platform.txt")
    call("branch", "weekend")
    call("splice", "weekend", 9, 14, "--text", "23:45", "--expect", "r1")
    call("splice", "main", 15, 18, "--text", "东候船室", "--expect", "r1")
    call("graft", "main", 9, 14, "weekend", 9, 14, "--expect", "r3")
    call("branches")
    call("log")
    call("spans", "main")
    call("locate", "main", 9)
    call("stats")
    published = call("show", "main", utf8=True)
    assert published == "渡口 🌉\n末班船 23:45\n东候船室开放。\n".encode("utf-8")
    (directory / "published.txt").write_bytes(published)
    print("published.txt")
    print(published.decode("utf-8"), end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="output directory without an existing bulletin.folio")
    run(parser.parse_args().output)
