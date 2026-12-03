"""Regression tests against an edition on disk, including deterministic write failures."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import export_audio
from render import render


def hashes(path):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(path.iterdir()) if f.is_file()}


def run():
    report = {}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        out = folder / "edition"
        shutil.copytree(ROOT / "audio", out)
        (out / "listener.txt").write_text("keep")
        score = json.loads((ROOT / "score.json").read_text())
        for name in ("spaces.json", "phrases.csv"):
            shutil.copy2(ROOT / name, folder / name)
        phrases = (folder / "phrases.csv").read_text().replace("0.97,0.95", "0.40,0.95", 1)
        (folder / "phrases.csv").write_text(phrases)
        old = hashes(out)
        for name in ("three-doors", "A-dry", "B-passage", "C-vacancy", "01-palm", "THREE-DOORS"):
            score["parts"][1]["name"] = name
            (folder / "score.json").write_text(json.dumps(score))
            try:
                render(folder, out)
            except ValueError as e:
                assert "duplicate WAV output" in str(e) and hashes(out) == old
                report["collision_"+name] = str(e)
            else:
                raise AssertionError(name)
        shutil.copy2(ROOT / "score.json", folder / "score.json")
        blocked = out / "03-vacancy.wav"
        blocked.unlink()
        blocked.mkdir()
        obstructed = hashes(out)
        try:
            render(folder, out)
        except ValueError as e:
            assert hashes(out) == obstructed
            report["occupied_directory"] = str(e)
        else:
            raise AssertionError("directory accepted")
        blocked.rmdir()
        shutil.copy2(ROOT / "audio" / blocked.name, blocked)
        original = os.replace
        def fail_fourth(src, dst):
            if Path(dst) == blocked and Path(src).parent.name != "previous":
                raise OSError("injected fourth publish failure")
            return original(src, dst)
        with patch.object(export_audio.os, "replace", fail_fourth):
            try:
                render(folder, out)
            except OSError as e:
                assert hashes(out) == old
                report["interrupted_publish"] = str(e)
            else:
                raise AssertionError("fault not detected")
        with contextlib.redirect_stdout(io.StringIO()):
            render(folder, out)
        new = hashes(out)
        assert new["three-doors.wav"] != old["three-doors.wav"]
        assert new["listener.txt"] == old["listener.txt"]
        report["old_master_sha256"] = old["three-doors.wav"]
        report["retry_master_sha256"] = new["three-doors.wav"]
        report["preserved_files_after_fault"] = len(old)
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
