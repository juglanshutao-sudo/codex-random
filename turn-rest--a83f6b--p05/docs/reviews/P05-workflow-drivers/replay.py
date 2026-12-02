"""Resolve the project entry point and keep generated fixtures outside its tree."""
import argparse
import os
from pathlib import Path
import tempfile


def settings():
    parser = argparse.ArgumentParser(description="Replay independent workflow checks.")
    parser.add_argument("--project-root", type=Path, default=os.environ.get("REVIEW_PROJECT_ROOT", Path(__file__).resolve().parents[3]), help="project directory containing turnrest.py (default: packaged product)")

    args = parser.parse_args()
    args.project_root = args.project_root.resolve()
    if not (args.project_root / "turnrest.py").is_file():
        parser.error(f"expected {args.project_root / 'turnrest.py'}; set --project-root")
    return args


def workspace():
    return tempfile.TemporaryDirectory(prefix="p05-workflow-review-")
