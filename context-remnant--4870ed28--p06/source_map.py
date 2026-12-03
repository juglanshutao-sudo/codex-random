"""Bind raw report bytes to source bytes at collection, then map physical context lines."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import sys
import tokenize

from model import ReportError, unique_keys

LOCK_SCHEMA = "context-remnant/source-lock/1"
MAPPER_VERSION = "7.12.0"


def digest(content):
    return hashlib.sha256(content).hexdigest()


def source_path(root, name):
    posix = PurePosixPath(name)
    if (posix.is_absolute() or PureWindowsPath(name).drive or "\\" in name
            or ".." in posix.parts or str(posix) != name or posix.suffix != ".py"):
        raise ReportError(f"expected a relative POSIX .py path inside the source root: {name!r}")
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ReportError(f"source path escapes the root or is not a regular file: {name!r}")
    return path


def interpreter():
    return [sys.implementation.name, *sys.version_info[:2]]


def make_lock(paths, root):
    """Called in the checkout used for collection, while report and source are still paired."""
    root = Path(root).resolve(strict=True)
    reports = {}
    protected = list(paths)
    for path in paths:
        raw = Path(path).read_bytes()
        report = json.loads(raw, object_pairs_hook=unique_keys)
        if (not isinstance(report, dict) or not isinstance(report.get("files"), dict)
                or not isinstance(report.get("meta"), dict) or report["meta"].get("show_contexts") is not True):
            raise ReportError(f"{path!s}: expected coverage JSON produced with --show-contexts")
        files = {}
        for name in sorted(report["files"]):
            target = source_path(root, name)
            files[name] = digest(target.read_bytes())
            protected.append(target)
        reports[digest(raw)] = files
    return {"schema": LOCK_SCHEMA, "interpreter": interpreter(), "reports": reports}, protected


class SourceMapper:
    def __init__(self, root, lock_file):
        self.root = Path(root).resolve(strict=True)
        lock_file = Path(lock_file) if lock_file else self.root / "context-remnant.lock.json"
        self.protected = [lock_file]
        self.cache = {}
        try:
            content = lock_file.read_bytes()
        except FileNotFoundError as exc:
            raise ReportError(f"missing capture-time source lock {str(lock_file)!r}; "
                              "use 'pin' in the original measurement checkout") from exc
        self.lock_digest = digest(content)
        lock = json.loads(content, object_pairs_hook=unique_keys)
        if (not isinstance(lock, dict) or lock.get("schema") != LOCK_SCHEMA
                or not isinstance(lock.get("reports"), dict)):
            raise ReportError("invalid capture-time source lock")
        if lock.get("interpreter") != interpreter():
            raise ReportError(f"source mapping requires capture interpreter {lock.get('interpreter')!r}")
        self.reports = lock["reports"]
        try:
            import coverage
            from coverage.parser import PythonParser
        except ImportError as exc:
            raise ReportError(f"source mapping requires coverage=={MAPPER_VERSION}") from exc
        if coverage.__version__ != MAPPER_VERSION:
            raise ReportError(f"source mapping requires coverage=={MAPPER_VERSION}")
        self.parser_type = PythonParser

    def evidence(self, report_hash, version, names):
        if version != MAPPER_VERSION:
            raise ReportError(f"source mapping supports reports made by coverage.py {MAPPER_VERSION}")
        checksums = self.reports.get(report_hash)
        if not isinstance(checksums, dict) or set(checksums) != set(names):
            raise ReportError("report bytes or file list do not match the capture-time source lock")
        return checksums

    def parser(self, name, checksum):
        key = (name, checksum)
        if not isinstance(checksum, str):
            raise ReportError(f"invalid source digest for {name!r}")
        if key in self.cache:
            return self.cache[key]
        target = source_path(self.root, name)
        raw = target.read_bytes()
        if digest(raw) != checksum:
            raise ReportError(f"source SHA-256 mismatch for {name!r}; restore the capture checkout")
        self.protected.append(target)
        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
        text = raw.decode(encoding).replace("\r\n", "\n").replace("\r", "\n")
        parser = self.parser_type(text=text, filename=str(target))
        from coverage.exceptions import CoverageException
        try:
            parser.parse_source()
        except CoverageException as exc:
            raise ReportError(f"cannot parse source {name!r}: {exc}") from exc
        self.cache[key] = parser
        return parser
