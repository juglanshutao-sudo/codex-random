"""Audit an operator-provided official Super Tank ZIP with native MAME before/after."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

TOOL = Path(__file__).resolve().parents[1] / "clonezip.py"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mame", required=True, help="MAME executable or wrapper")
    p.add_argument("--zip", type=Path, required=True, help="personally obtained official supertnk.zip")
    args = p.parse_args()
    mame = shutil.which(args.mame)
    if not mame:
        p.error("MAME not found")
    mame = str(Path(mame).absolute())
    trace = {"machine": "supertnk", "source": "https://www.mamedev.org/roms/supertnk/",
             "source_zip_sha256": hashlib.sha256(args.zip.read_bytes()).hexdigest()}
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)
        base, vols = cwd / "baseline", cwd / "volumes"
        base.mkdir()
        vols.mkdir()
        shutil.copyfile(args.zip, base / "supertnk.zip")

        def run(*command, ok=True):
            result = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
            if ok and result.returncode:
                raise RuntimeError(f"{command} returned {result.returncode}: {result.stdout}{result.stderr}")
            return result

        def audit(folder):
            result = run(mame, "-noreadconfig", "-rompath", folder, "-verifyroms", "supertnk", ok=False)
            return {"exit": result.returncode, "text": (result.stdout + result.stderr).strip()}

        trace["mame_version"] = run(mame, "-help").stdout.splitlines()[0]
        trace["baseline"] = audit("baseline")
        assert trace["baseline"]["exit"] == 0, trace["baseline"]
        (cwd / "list.xml").write_text(run(mame, "-noreadconfig", "-listxml", "supertnk").stdout)
        trace["split"] = {}
        with zipfile.ZipFile(base / "supertnk.zip") as src, zipfile.ZipFile(vols / "supertnk.zip", "w") as a, zipfile.ZipFile(vols / "second.zip", "w") as b:
            for i, entry in enumerate(x for x in src.infolist() if not x.is_dir()):
                name = "operator-label.bin" if i == 1 else entry.filename
                part = (a, b)[i % 2]
                part.writestr(name, src.read(entry))
                trace["split"][entry.filename] = [Path(part.filename).name, name]
        trace["partial"] = audit("volumes")
        assert trace["partial"]["exit"] != 0, trace["partial"]
        trace["tool"] = run(sys.executable, str(TOOL), "--xml", "list.xml", "--machine", "supertnk",
                            "--source", "supertnk=volumes/supertnk.zip", "--source", "supertnk=volumes/second.zip",
                            "--out", "rebuilt").stdout.strip()
        report = json.loads((cwd / "rebuilt/audit.json").read_text())
        trace["members"] = [{k: v[k] for k in ("name", "match", "selected")} for v in report["members"]]
        trace["rebuilt_sha256"] = report["archive_sha256"]
        shutil.rmtree(base)
        shutil.rmtree(vols)
        trace["isolated_rompath_contents"] = sorted(x.name for x in (cwd / "rebuilt").iterdir())
        trace["isolated"] = audit("rebuilt")
        assert trace["isolated"]["exit"] == 0, trace["isolated"]
        assert any(x["match"] == "content_alias" for x in trace["members"])
    print(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
