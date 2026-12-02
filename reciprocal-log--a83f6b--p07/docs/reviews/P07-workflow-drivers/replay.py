"""Resolve the project entry point and keep generated fixtures outside its tree."""
import argparse
import os
from pathlib import Path
import tempfile


def settings():
    parser = argparse.ArgumentParser(description="Replay independent workflow checks.")
    parser.add_argument("--project-root", type=Path, default=os.environ.get("REVIEW_PROJECT_ROOT", Path(__file__).resolve().parents[3]), help="project directory containing reciprocal.py (default: packaged product)")
    parser.add_argument("--logs", type=Path, default=os.environ.get("REVIEW_LOGS"), help="directory of the four 2024 CQ WW CW sample files")
    args = parser.parse_args()
    args.project_root = args.project_root.resolve()
    if not (args.project_root / "reciprocal.py").is_file():
        parser.error(f"expected {args.project_root / 'reciprocal.py'}; set --project-root")
    return args


def workspace():
    return tempfile.TemporaryDirectory(prefix="p07-workflow-review-")
