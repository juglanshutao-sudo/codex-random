"""Replay review cases against read-only source files and real GNU MO output."""
import gettext
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
MSGFMT = os.getenv("MSGFMT", "msgfmt")
CASES = {
    "stale": (0, 1, ["fichier", "fichiers"], "translated", 2),
    "fuzzy": (1, 1, ["file", "directories"], "fuzzy", 0),
    "fixed": (0, 0, ["fichier", "répertoires"], "translated", 0),
    "duplicate": (2, 2, None, None, 0),
}


def run(command, directory):
    return subprocess.run(command, cwd=directory, capture_output=True, text=True,
                          env={**os.environ, "LC_ALL": "C.UTF-8"})


def hashes(files, root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def main():
    observations = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(ROOT / "demo/plural", root, dirs_exist_ok=True)
        inputs = sorted([*root.rglob("*.po"), *root.rglob("*.pot")])
        for path in inputs:
            path.chmod(0o444)
        before = hashes(inputs, root)
        for case, (normal, strict, outputs, status, stale) in CASES.items():
            catalog = Path(case, "fr.po")
            binary = Path(case + ".mo")
            compiler = run([MSGFMT, "-o", binary, catalog], root)
            cli = [sys.executable, "-B", ROOT / "fallout.py", "base", case, "--format", "json"]
            report = run(cli, root)
            assert report.returncode == normal, (case, report.stderr)
            assert run([*cli, "--gate", "regression-or-stale"], root).returncode == strict
            record = {"msgfmt_exit": compiler.returncode, "default_exit": normal, "strict_exit": strict}
            if case == "duplicate":
                assert compiler.returncode != 0 and re.search(r'fr\.po:11:', compiler.stderr)
                assert "fr.po: line 11:" in report.stderr and report.stdout == ""
                record["msgfmt_diagnostic"] = compiler.stderr.splitlines()[0]
                record["cli_diagnostic"] = report.stderr.strip()
            else:
                assert compiler.returncode == 0, compiler.stderr
                with (root / binary).open("rb") as fp:
                    mo = gettext.GNUTranslations(fp)
                runtime = [mo.ngettext("file", "directories", n) for n in (1, 2)]
                assert runtime == outputs
                parsed = json.loads(report.stdout)
                assert parsed["matrix"][0]["stale_compiled"] == stale
                assert all(row["new"] == status and row["template_plural_changed"] is True
                           for row in parsed["slots"])
                record.update(runtime=runtime, new=status, stale_compiled=stale)
            observations[case] = record
        assert hashes(inputs, root) == before
        version = run([MSGFMT, "--version"], root).stdout.splitlines()[0]
        print(json.dumps({"compiler": version, "readonly_files_verified": len(before),
                          "observations": observations}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
