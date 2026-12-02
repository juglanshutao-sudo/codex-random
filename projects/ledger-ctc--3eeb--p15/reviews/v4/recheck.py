"""Exercise P15 file creation and replacement through the public CLI on POSIX."""
import csv
import json
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave


def permission(path):
    return stat.S_IMODE(path.stat().st_mode)


def audit(project, folder):
    rows = []
    model = project / "examples/frame-model.json"
    sample = project / "examples/repeat.wav"

    def cli(mask, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(project / "ledger.py"), *map(str, args)],
            cwd=folder, umask=mask, capture_output=True, text=True,
        )
        if result.returncode != expected or "Traceback" in result.stderr:
            raise RuntimeError((args, result.returncode, result.stderr))
        return result

    def record(case, mask, path, before, expected):
        actual = permission(path)
        rows.append(dict(case=case, file=path.name, umask=f"{mask:04o}", before=before,
                         actual=f"{actual:04o}", expected=f"{expected:04o}", pass_mode=actual == expected))

    def seed(path, mode):
        path.write_bytes(b"previous export\n")
        path.chmod(mode)

    for mask in (0o022, 0o077):
        dest = folder / f"outputs-{mask:04o}"
        dest.mkdir()
        frames, report = dest / "frames.csv", dest / "report.json"
        decode = ["decode", model, sample, "--frames", frames, "--json", report]
        cli(mask, *decode)
        data = json.loads(report.read_bytes())
        assert data["candidates"][0]["notes"] == "CCDAGE"
        with frames.open(newline="") as stream:
            assert len(list(csv.DictReader(stream))) == data["frames"]
        for path in (frames, report):
            record("create", mask, path, "absent", 0o666 & ~mask)

        seed(frames, 0o600)
        seed(report, 0o664)
        cli(mask, *decode, "--force")
        assert json.loads(report.read_bytes()) == data
        assert frames.read_bytes() == (project / "examples/repeat.frames.csv").read_bytes()
        record("replace-decode", mask, frames, "0600", 0o600)
        record("replace-decode", mask, report, "0664", 0o664)

    mixed = folder / "mixed"
    mixed.mkdir()
    audio, truth = mixed / "score.wav", mixed / "truth.json"
    seed(audio, 0o660)
    cli(0o077, "synth", "CGGC", audio, "--truth", truth, "--force")
    with wave.open(str(audio), "rb") as stream:
        assert stream.getnframes() > 0
    assert json.loads(truth.read_bytes())["notes"] == "CGGC"
    record("replace-synth", 0o077, audio, "0660", 0o660)
    record("create-synth-with-force", 0o077, truth, "absent", 0o600)

    trained = mixed / "model.json"
    seed(trained, 0o600)
    cli(0o022, "train", trained, "--phrases", "8", "--force")
    assert json.loads(trained.read_bytes())["format"] == "ledger-frame-v1"
    record("replace-train", 0o022, trained, "0600", 0o600)

    failed = folder / "failed"
    failed.mkdir()
    first, second = failed / "frames.csv", failed / "report.json"
    seed(second, 0o640)
    collision = cli(0o022, "decode", model, sample, "--frames", first, "--json", second, expected=2)
    assert sorted(failed.iterdir()) == [second]
    assert second.read_bytes() == b"previous export\n" and permission(second) == 0o640
    seed(first, 0o600)
    missing = cli(0o022, "decode", model, sample, "--frames", first,
                  "--json", failed / "missing" / "out.json", "--force", expected=2)
    assert set(failed.iterdir()) == {first, second}
    assert first.read_bytes() == b"previous export\n" and permission(first) == 0o600
    assert second.read_bytes() == b"previous export\n" and permission(second) == 0o640
    return dict(
        modes=rows, mode_mismatches=sum(not row["pass_mode"] for row in rows),
        prepublication_failures=[
            dict(case="existing second file, default", returncode=collision.returncode,
                 first="absent", second="unchanged content, 0640", extra_files=0),
            dict(case="missing second parent, force", returncode=missing.returncode,
                 first="unchanged content, 0600", extra_files=0),
        ],
    )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -B recheck.py /path/to/P15")
    with TemporaryDirectory(prefix="p15-audit-", dir="/tmp") as temporary:
        result = audit(Path(sys.argv[1]).resolve(), Path(temporary))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(1 if result["mode_mismatches"] else 0)
