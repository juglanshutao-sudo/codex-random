"""Replay a final independent probe against a checkout or unpacked git archive."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROBES = HERE / "probes"
INPUTS = HERE / "inputs"


def project(root, number):
    matches = list(root.glob(f"*--33f78d6c--p{number}"))
    if len(matches) != 1 or not matches[0].is_dir():
        raise ValueError(f"expected exactly one batch project P{number} under {root}")
    return matches[0]


def checked_input(path, expected):
    if path is None or not path.is_file():
        raise ValueError("missing historical input; see README.md")
    with path.open("rb") as stream:
        h = hashlib.file_digest(stream, "sha256")
    if h.hexdigest() != expected:
        raise ValueError(f"historical input SHA-256 differs: {path.name}")
    return path.resolve()


def replay(args):
    slot = args.slot[1:]
    source = project(args.repo.resolve(), slot)
    work = args.out.resolve()
    work.mkdir(exist_ok=False)
    (work / source.name).symlink_to(source, target_is_directory=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OPENBLAS_NUM_THREADS="1")
    if args.chromium:
        env["REVIEW_CHROMIUM"] = str(args.chromium.resolve())
    elif shutil.which("chromium"):
        env["REVIEW_CHROMIUM"] = shutil.which("chromium")

    def run(script, *params, cwd=work):
        command = [sys.executable, "-B", script, *params]
        dest = cwd / (Path(script).stem + ".log")
        with dest.open("wb") as output:
            status = subprocess.run(command, cwd=cwd, env=env,
                                    stdout=output, stderr=subprocess.STDOUT).returncode
        print(dest.read_text(errors="replace"), end="", flush=True)
        if status:
            raise RuntimeError(f"{Path(script).name} exited {status}; see {dest}")

    if slot in {"01", "02", "03", "04"}:
        aliases = {"01": {"s01": "sensitivity"}, "02": {"r02": "evidence"},
                   "03": {"r03": "evidence", "signs.csv": "sensitivity/trials.csv"},
                   "04": {"s04": "evidence/binary"}}
        for short, relative in aliases[slot].items():
            data = source / relative
            (work / short).symlink_to(data, target_is_directory=data.is_dir())
        run(PROBES / "method.py", "p" + slot)
    elif slot in {"05", "06", "11", "12"}:
        if slot == "05":
            archive = checked_input(args.markers_zip, "7b8384cb3176d2b5663b2d07860d3b251aee3f8caf63b8759e0cddc33b764d4e")
            (work / "marker-samples.zip").symlink_to(archive)
        if slot in {"06", "11"}:
            if args.v1_root is None:
                raise ValueError("this probe requires --v1-root; see README.md")
            old_project = project(args.v1_root.resolve(), slot)
            history = work / "history"
            history.mkdir()
            (history / old_project.name).symlink_to(old_project, target_is_directory=True)
            run(PROBES / ("v1_" + slot + ".py"), cwd=history)
        if slot == "12":
            run(source / "measure.py", "--emit-schedule", work / "large12.json")
        run(PROBES / ("check" + slot + ".py"))
    elif slot in {"09", "10", "14"}:
        run(PROBES / "visual_review.py", args.slot)
        if slot == "10":
            run(PROBES / "visual_diag.py")
    else:
        if slot == "07":
            run(PROBES / "prepare07.py")
        if slot == "08":
            catalog = checked_input(args.de_po, "51f0bc551a578b02f2cf8b59dd586afb3667fdae2a8f54ed99f6617103f75297")
            (work / "upstream-de.po").symlink_to(catalog)
            for path in INPUTS.glob("p08-*.po"):
                shutil.copyfile(path, work / path.name)
        if slot == "16":
            (work / "p16-run").mkdir()
            # Preserve the review's CRLF and unterminated last record across Git checkout modes.
            lines = (INPUTS / "history-events.jsonl").read_bytes().splitlines()
            encoded = b"".join(line + (b"\r\n" if i % 2 else b"\n") for i, line in enumerate(lines))
            data = encoded.rstrip(b"\r\n")
            if hashlib.sha256(data).hexdigest() != "60510bb1704cd1395555a8e482d0020d028b563058496bcd9d0f92de97dc3333":
                raise ValueError("historical event stream SHA-256 differs")
            (work / "p16-run/events.jsonl").write_bytes(data)
        run(PROBES / ("system" + slot + ".py"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", choices=[f"P{i:02}" for i in range(1, 17)])
    parser.add_argument("--repo", required=True, type=Path, help="reviewed checkout or unpacked archive root")
    parser.add_argument("--out", required=True, type=Path, help="a new directory under an existing parent")
    parser.add_argument("--v1-root", type=Path, help="historical source root for P06 or P11")
    parser.add_argument("--markers-zip", type=Path, help="BWF MetaEdit issue 107 ZIP for P05")
    parser.add_argument("--de-po", type=Path, help="Git v2.49.0 po/de.po for P08")
    parser.add_argument("--chromium", type=Path, help="Chromium executable for browser probes")
    try:
        replay(parser.parse_args())
    except (ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
