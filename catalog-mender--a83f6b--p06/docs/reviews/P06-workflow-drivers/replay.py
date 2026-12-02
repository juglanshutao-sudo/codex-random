"""Resolve the project entry point and keep generated fixtures outside its tree."""
import argparse
import os
from pathlib import Path
import tempfile


def settings():
    parser = argparse.ArgumentParser(description="Replay independent workflow checks.")
    parser.add_argument("--project-root", type=Path, default=os.environ.get("REVIEW_PROJECT_ROOT", Path(__file__).resolve().parents[3]), help="project directory containing catalog_mender.py (default: packaged product)")

    args = parser.parse_args()
    args.project_root = args.project_root.resolve()
    if not (args.project_root / "catalog_mender.py").is_file():
        parser.error(f"expected {args.project_root / 'catalog_mender.py'}; set --project-root")
    return args


def workspace():
    return tempfile.TemporaryDirectory(prefix="p06-workflow-review-")

def compiler():
    import shutil
    command = os.environ.get("MSGFMT", "msgfmt")
    found = shutil.which(command)
    if not found and "MSGFMT" in os.environ:
        raise SystemExit(f"MSGFMT is set but the executable cannot be found: {command}")
    if found:
        return found
    print("SKIP GNU msgfmt compilation and MO runtime checks: msgfmt is unavailable.")
    return None
