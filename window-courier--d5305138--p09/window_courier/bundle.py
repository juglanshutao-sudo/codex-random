"""Portable bundles, fresh-directory writes and strict executable replay."""
import json
import os
from pathlib import Path
import shutil
import tempfile
from . import __version__
from .config import Config, CourierError
from .faults import ReplayError
from .oracle import check, digest
from .simulation import simulate


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8")


def read_json(path):
    path = Path(path)
    if path.stat().st_size > 128 * 1024 * 1024:
        raise CourierError(f"JSON artifact exceeds 128 MiB: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"), parse_constant=lambda token: (_ for _ in ()).throw(ValueError(f"non-finite number {token}")))
    except (UnicodeError, ValueError) as exc:
        raise CourierError(f"invalid JSON in {path}: {exc}") from exc


def read_payload(path):
    path = Path(path)
    if not path.is_file():
        raise CourierError(f"input must be a regular byte file: {path}")
    if path.stat().st_size > 16 * 1024 * 1024:
        raise CourierError("input exceeds the 16 MiB in-memory experiment limit")
    return path.read_bytes()


def bundle_bytes(payload, result):
    return {
        "input.bin": payload,
        "recovered.bin": result.recovered,
        "events.jsonl": ("".join(canonical(row) + "\n" for row in result.events)).encode("utf-8"),
        "decisions.json": json_bytes({"schema": "window-courier-decisions-v1", "input_sha256": digest(payload), "decisions": result.decisions}),
    }


def write_bundle(destination, payload, result, source_name="input.bin"):
    destination = Path(destination)
    if destination.exists():
        raise CourierError(f"output already exists: {destination}; choose a fresh directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    files = bundle_bytes(payload, result)
    manifest = {"schema": "window-courier-run-v1", "software_version": __version__,
                "source_name": Path(source_name).name, "config": result.config.to_dict(),
                "stats": result.stats, "files": {name: digest(data) for name, data in files.items()}}
    report = check(payload, result.recovered, result.events, result.stats)
    files["manifest.json"] = json_bytes(manifest)
    files["verification.json"] = json_bytes(report)
    temporary = Path(tempfile.mkdtemp(prefix=f".{destination.name}-", dir=destination.parent))
    try:
        for name, data in files.items():
            (temporary / name).write_bytes(data)
        if destination.exists():
            raise CourierError(f"output appeared during write: {destination}")
        os.rename(temporary, destination)
    except BaseException:
        shutil.rmtree(temporary)
        raise
    return report


def load_bundle(directory):
    directory = Path(directory)
    manifest = read_json(directory / "manifest.json")
    if not isinstance(manifest, dict) or manifest.get("schema") != "window-courier-run-v1":
        raise ReplayError("unsupported run bundle schema")
    required = {"input.bin", "recovered.bin", "events.jsonl", "decisions.json"}
    if not isinstance(manifest.get("files"), dict) or set(manifest["files"]) != required:
        raise ReplayError("bundle file inventory differs from the required four artifacts")
    for name in sorted(required):
        if digest((directory / name).read_bytes()) != manifest["files"][name]:
            raise ReplayError(f"artifact checksum mismatch: {name}")
    payload = read_payload(directory / "input.bin")
    trace = read_json(directory / "decisions.json")
    if not isinstance(trace, dict) or set(trace) != {"schema", "input_sha256", "decisions"} or trace["schema"] != "window-courier-decisions-v1":
        raise ReplayError("unsupported decision trace schema")
    if trace["input_sha256"] != digest(payload):
        raise ReplayError("decision trace source hash mismatch")
    return manifest, payload, trace["decisions"]


def replay_bundle(directory, destination):
    manifest, payload, decisions = load_bundle(directory)
    config = Config.from_dict(manifest.get("config"))
    result = simulate(payload, config, replay=decisions)
    for name, data in bundle_bytes(payload, result).items():
        if digest(data) != manifest["files"][name]:
            raise ReplayError(f"replayed artifact diverges: {name}")
    if result.stats != manifest.get("stats"):
        raise ReplayError("replayed statistics diverge")
    report = write_bundle(destination, payload, result, manifest.get("source_name", "input.bin"))
    return result, report
