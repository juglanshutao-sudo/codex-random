"""Replay V1's destructive-report case, link aliases, and failed publication."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

from audit import write_report

ROOT = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory() as td:
        directory = Path(td)
        source = directory / "corpus"
        shutil.copytree(ROOT / "poems", source)
        original = {file.name: file.read_bytes() for file in source.iterdir()}
        soft = directory / "symlink.txt"
        soft.symlink_to(source / "e.txt")
        hard = directory / "hardlink.txt"
        os.link(source / "i.txt", hard)
        folder_alias = directory / "source-alias"
        folder_alias.symlink_to(source, target_is_directory=True)
        for dest in [source / "a.txt", soft, hard, folder_alias / "u.txt", directory / "missing" / "output.tsv", source]:
            result = subprocess.run([sys.executable, str(ROOT / "audit.py"), "--source", str(source),
                                     "--report", str(dest)], capture_output=True, text=True)
            assert result.returncode == 1 and "Traceback" not in result.stderr and "Cannot write" in result.stderr
            assert original == {f.name: f.read_bytes() for f in source.iterdir()}
            print(f"reject {dest.relative_to(directory)}; source byte-for-byte unchanged")
        report = directory / "index.tsv"
        report.write_text("previous edition")
        for failure in ["os.fsync", "os.replace"]:
            with patch(failure, side_effect=OSError("injected write failure")):
                try:
                    write_report(report, source, [])
                except OSError:
                    pass
                else:
                    raise AssertionError(failure)
            assert report.read_text() == "previous edition"
            assert not list(directory.glob(".vowel-*"))
            print(f"injected {failure} failure; previous report and temp directory intact")
        result = subprocess.run([sys.executable,str(ROOT / "audit.py"),"--source",str(source),
                                 "--report",str(report)], capture_output=True)
        assert result.returncode == 0 and report.read_bytes() == (ROOT/"edition"/"words.tsv").read_bytes()
        print("existing ordinary report replaced with exact release ledger")


if __name__ == "__main__":
    main()
