"""Run the audit on a Standard Ebooks source ZIP and a packaged EPUB (local inputs)."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]

def inspect(label, file):
    run = subprocess.run([sys.executable, ROOT / "note_return.py", file, "--json", "--strict"],
                         check=False, text=True, capture_output=True)
    report = json.loads(run.stdout)
    if "error" in report:
        raise ValueError(report["error"])
    print(label, "strict_exit", run.returncode, "spine", len(report["spine"]),
          "summary", report["summary"], "statuses",
          dict(Counter(r["status"] for r in report["references"])), "notices", report["notices"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_zip", type=Path)
    parser.add_argument("epub", type=Path)
    args = parser.parse_args()
    with ZipFile(args.source_zip) as source, TemporaryDirectory() as temp:
        print("source SHA256", sha256(args.source_zip.read_bytes()).hexdigest(),
              "git archive comment", source.comment.decode())
        prefix = next(p[:-len("mimetype")] for p in source.namelist() if p.endswith("/src/mimetype"))
        book = Path(temp) / "book.epub"
        with ZipFile(book, "w") as out:
            out.writestr("mimetype", source.read(prefix + "mimetype"))
            for name in source.namelist():
                if name.startswith(prefix) and not name.endswith(("/", "/mimetype")):
                    out.writestr(name[len(prefix):], source.read(name), compress_type=ZIP_DEFLATED)
        inspect("War and Peace (packaged src)", book)
    print("EPUB SHA256", sha256(args.epub.read_bytes()).hexdigest())
    inspect("Accessible EPUB 3 (release)", args.epub)

if __name__ == "__main__":
    main()
