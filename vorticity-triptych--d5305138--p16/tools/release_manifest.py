"""Build/verify the explicit immutable payload, excluding mutable review/status records."""
from pathlib import Path
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "evidence/v3/release-payload.json"
PREFIXES = ("tidal/", "tests/", "examples/", "tools/", "recipes/", "outputs/master/",
            "outputs/directions/", "outputs/recovery/", "outputs/v3/", "evidence/")
FILES = {"requirements.txt", ".gitignore", "docs/design.md", "docs/sources.md",
         "docs/visual-decisions.md", "docs/render-recovery.md", "docs/checkpoint-v2.md",
         "docs/checkpoint-transport.md", "docs/transport-v3-protocol.md",
         "docs/transport-v3-implementation.md", "docs/transport-v3-results.md",
         "docs/manifest-scope.md"}
EXCLUDED = {"evidence/v3/release-payload.json", "evidence/v3/release-verification.json",
            "evidence/v3/driver-status.json", "evidence/v3/driver.lock"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def selected(path):
    name = path.relative_to(ROOT).as_posix()
    if path.is_symlink() or not path.is_file() or "__pycache__" in path.parts or name.endswith(".pyc"):
        return False
    if name in EXCLUDED:
        return False
    if name.startswith("outputs/v3/checkpoints/pair-") and name.endswith(".npz"):
        return False
    if name.startswith("outputs/v3/segments/") and name.endswith(".mp4"):
        return False
    return name in FILES or name.startswith(PREFIXES)


def entries():
    return [{"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size, "sha256": digest(path)}
            for path in sorted(ROOT.rglob("*")) if selected(path)]


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "verify"))
    args = parser.parse_args()
    current = entries()
    if args.command == "build":
        render = json.loads((ROOT / "outputs/v3/comparison-report.json").read_text())
        for name, expected in render["source_binding"].items():
            if digest(ROOT / name) != expected:
                raise ValueError(f"Frozen numerical producer changed: {name}")
        result = {"schema": "tidal-release-payload-1", "edition": "3.0.0",
                  "scope": "Named executable sources, immutable design/method records, frozen score/study, V1 history and V2/V3 numerical/media evidence. Not the complete repository tree.",
                  "prefixes": list(PREFIXES), "named_files": sorted(FILES),
                  "excluded": sorted(EXCLUDED),
                  "excluded_categories": ["README, project.json, owner reports, iterations, handoff/status and all review documents",
                      "outputs/scratch and Python caches", "raw V3 pair NPZ reconstructable caches", "duplicate V3 segment MP4 files"],
                  "checkpoint_representation": "18 original-byte parts plus six whole-file/part manifests. Raw NPZ caches are restored by tools/checkpoint_parts.py; their bytes are not duplicated in this payload.",
                  "historical_manifest": "evidence/artifact-manifest.json binds the historical V1 snapshot only, including its then-current mutable records.",
                  "complete_tree_binding": "The root publisher's final Git tree, not this manifest, binds mutable documents and independent-review status.",
                  "producer_fingerprint": render["fingerprint"], "producer_source_binding": render["source_binding"],
                  "files": current, "file_count": len(current), "total_bytes": sum(x["bytes"] for x in current),
                  "canonical_entries_sha256": canonical_hash(current)}
        DESTINATION.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    else:
        result = json.loads(DESTINATION.read_text())
        if result["files"] != current or result["canonical_entries_sha256"] != canonical_hash(current):
            old = {r["path"]: r for r in result["files"]}; new = {r["path"]: r for r in current}
            changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
            raise ValueError("Payload mismatch: " + ", ".join(changed))
        assert result["file_count"] == len(current)
        assert result["total_bytes"] == sum(r["bytes"] for r in current)
    print(json.dumps({"command": args.command, "status": "passed", "file_count": len(current),
                      "total_bytes": result["total_bytes"], "canonical_entries_sha256": result["canonical_entries_sha256"]}, indent=2))


if __name__ == "__main__":
    main()
