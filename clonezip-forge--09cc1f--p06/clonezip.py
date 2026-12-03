#!/usr/bin/env python3
"""Rebuild a single MAME machine from local, explicitly labelled ROM ZIPs."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib


class Blocked(ValueError):
    pass


def flat(name):
    return bool(name and name not in (".", "..") and
                all(ord(c) >= 32 and c not in '/\\:\x00' for c in name))


def fingerprint(stream, sink=None):
    sha1 = hashlib.sha1()
    crc = size = 0
    while chunk := stream.read(256 * 1024):
        size += len(chunk)
        crc = zlib.crc32(chunk, crc)
        sha1.update(chunk)
        if sink is not None:
            sink.write(chunk)
    return (size, f"{crc:08x}", sha1.hexdigest())


def fields(digest):
    return dict(zip(("size", "crc", "sha1"), digest))


def load_manifest(path, target, report):
    graph, roms = {}, {}
    issues = report["blockers"]
    with path.open("rb") as xml:
        events = ET.iterparse(xml, events=("start", "end"))
        _, root = next(events)
        if root.tag != "mame":
            raise Blocked("Expected a MAME -listxml document")
        report["mame_build"] = root.get("build")
        for event, node in events:
            if event != "end" or node.tag != "machine":
                continue
            name = node.get("name")
            if not name or name in graph:
                raise Blocked(f"Missing or duplicate machine name: {name!r}")
            dependencies = []
            if node.find("disk") is not None:
                dependencies.append("CHD")
            if node.find("biosset") is not None or node.get("isbios") == "yes":
                dependencies.append("BIOS")
            if node.find("sample") is not None or node.get("sampleof"):
                dependencies.append("samples")
            graph[name] = {
                "parents": [(role, node.get(role)) for role in ("romof", "cloneof") if node.get(role)],
                "devices": tuple(x.get("name") for x in node.findall("device_ref")),
                "kinds": dependencies, "has_rom": node.find("rom") is not None,
                "device": node.get("isdevice") == "yes", "runnable": node.get("runnable") != "no",
            }
            if name == target:
                folded = {}
                for item in node.findall("rom"):
                    label = item.get("name")
                    if not flat(label):
                        issues.append(f"Unsupported target ROM name: {label!r}")
                        continue
                    if item.get("status", "good") != "good" or item.get("bios") or item.get("optional") == "yes":
                        issues.append(f"Unsupported ROM state: {label}, status={item.get('status', 'good')}, bios={item.get('bios')}, optional={item.get('optional')}")
                        continue
                    size, crc, sha = item.get("size", ""), item.get("crc", "").lower(), item.get("sha1", "").lower()
                    if not re.fullmatch(r"[0-9]+", size) or not re.fullmatch("[a-f0-9]{8}", crc) or not re.fullmatch("[a-f0-9]{40}", sha):
                        issues.append(f"Incomplete or invalid size/CRC/SHA-1: {label}")
                        continue
                    key = (int(size), crc, sha)
                    if label.casefold() in folded and (label not in roms or roms[label][0] != key):
                        issues.append(f"Conflicting target ROM name: {label}")
                        continue
                    folded[label.casefold()] = label
                    roms.setdefault(label, (key, set()))
                    if item.get("merge"):
                        roms[label][1].add(item.get("merge"))
            node.clear()
            root.clear()
    if target not in graph:
        raise Blocked(f"Unknown target machine: {target}")
    if graph[target]["device"] or not graph[target]["runnable"]:
        issues.append(f"Target is a device or is not runnable: {target}")
    if not roms:
        issues.append(f"No supported target ROMs: {target}")
    issues.extend(f"Unsupported {kind} dependency: {target}" for kind in graph[target]["kinds"])
    lineage, resolved_devices = [], set()

    def parents(name, chain):
        if name in chain:
            issues.append(f"Ancestry cycle: {' -> '.join((*chain, name))}")
            return
        if name in lineage:
            return
        if name not in graph:
            issues.append(f"Missing ancestor in listxml: {name}")
            return
        lineage.append(name)
        if name != target and "BIOS" in graph[name]["kinds"]:
            issues.append(f"Unsupported BIOS ancestor: {name}")
        for role, parent in graph[name]["parents"]:
            report["ancestry"].append({"machine": name, "relationship": role, "source": parent})
            parents(parent, (*chain, name))

    def devices(name):
        for dev in graph[name]["devices"]:
            if dev in resolved_devices:
                continue
            resolved_devices.add(dev)
            if dev not in graph or not graph[dev]["device"]:
                issues.append(f"Device definition unavailable: {dev}")
                continue
            details = graph[dev]
            if details["has_rom"] or details["kinds"] or details["parents"]:
                issues.append(f"Unsupported external device assets: {dev}")
            devices(dev)

    parents(target, ())
    devices(target)
    report["source_scope"] = lineage
    report["device_refs_checked"] = sorted(str(x) for x in resolved_devices)
    return roms


def source_spec(arg):
    owner, sep, path = arg.partition("=")
    if not sep or not owner or not path:
        raise argparse.ArgumentTypeError("Use MACHINE=PATH for each source")
    return owner, Path(path)


def inspect(roms, sources, stack, report):
    sizes = {key[0] for key, merges in roms.values()}
    keys = {(key[0], int(key[1], 16)) for key, _ in roms.values()}
    scan = report["scan"] = {"non_directory": 0, "skipped_size": 0, "skipped_crc": 0,
                             "hashed_members": 0, "hashed_bytes": 0}
    labels = set(roms)
    for _, merges in roms.values():
        labels.update(merges)
    by_digest, by_name = defaultdict(list), defaultdict(list)
    for source_id, (owner, path) in enumerate(sources):
        if owner not in report["source_scope"]:
            raise Blocked(f"Source outside target ancestry: {owner}={path}")
        z = stack.enter_context(zipfile.ZipFile(path))
        for ordinal, info in enumerate(z.infolist()):
            if info.is_dir():
                continue
            scan["non_directory"] += 1
            if info.filename not in labels:
                if info.file_size not in sizes:
                    scan["skipped_size"] += 1
                    continue
                if (info.file_size, info.CRC) not in keys:
                    scan["skipped_crc"] += 1
                    continue
            with z.open(info) as stream:
                actual = fingerprint(stream)
            scan["hashed_members"] += 1
            scan["hashed_bytes"] += actual[0]
            evidence = {"source_id": source_id, "machine": owner, "archive": str(path),
                        "ordinal": ordinal, "member": info.filename, **fields(actual)}
            candidate = (evidence, actual, z, info)
            by_digest[actual].append(candidate)
            by_name[info.filename].append(candidate)
    winners = {}
    for label, (digest, merges) in roms.items():
        def rank(candidate):
            ev = candidate[0]
            match = 0 if ev["member"] == label else 1 if ev["member"] in merges else 2
            return match, report["source_scope"].index(ev["machine"]), ev["source_id"], ev["ordinal"]

        record = {"name": label, "merge": sorted(merges), "expected": fields(digest),
                  "name_mismatches": [c[0] for n in sorted({label, *merges}) for c in by_name[n] if c[1] != digest]}
        candidates = by_digest[digest]
        if candidates:
            choice = min(candidates, key=rank)
            record["selected"] = choice[0]
            record["match"] = ["name", "merge", "content_alias"][rank(choice)[0]]
            winners[label] = choice
        else:
            record["selected"] = None
            report["blockers"].append(f"Missing required ROM: {label}")
        report["members"].append(record)
    return winners


def repack(staging, winners):
    with zipfile.ZipFile(staging, "x") as output:
        for name, (_, expected, archive, info) in winners.items():
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            with archive.open(info) as source, output.open(entry, "w", force_zip64=expected[0] >= 2**31) as sink:
                if fingerprint(source, sink) != expected:
                    raise Blocked(f"Source changed during copy: {info.filename}")
    with zipfile.ZipFile(staging) as output:
        if output.namelist() != list(winners):
            raise Blocked("Packed members differ from plan")
        for label, (_, expected, _, _) in winners.items():
            with output.open(label) as stream:
                if fingerprint(stream) != expected:
                    raise Blocked(f"Post-build verification failed: {label}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--xml", type=Path, required=True, help="same-version MAME -listxml")
    cli.add_argument("--machine", required=True, help="MAME machine short name")
    cli.add_argument("--source", type=source_spec, action="append", required=True,
                     metavar="MACHINE=ZIP", help="repeat for each local ZIP, including extra volumes of a machine")
    cli.add_argument("--out", type=Path, required=True, help="new output directory, including audit.json")
    args = cli.parse_args()
    if not re.fullmatch("[a-zA-Z0-9_-]+", args.machine):
        cli.error("Invalid machine short name")
    try:
        args.out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        cli.exit(2, f"Cannot create fresh output directory: {exc}\n")
    report = {"format": 1, "machine": args.machine, "status": "blocked", "manifest": str(args.xml),
              "sources": [{"machine": owner, "archive": str(path)} for owner, path in args.source],
              "ancestry": [], "members": [], "blockers": []}
    staging = args.out / ".pending"
    output = args.out / (args.machine + ".zip")
    try:
        roms = load_manifest(args.xml, args.machine, report)
        with ExitStack() as stack:
            if roms:
                winners = inspect(roms, args.source, stack, report)
                if not report["blockers"]:
                    repack(staging, winners)
                    with staging.open("rb") as f:
                        h = hashlib.sha256()
                        while chunk := f.read(256 * 1024):
                            h.update(chunk)
                    report.update(status="verified", archive=output.name, archive_sha256=h.hexdigest())
    except (OSError, ValueError, RuntimeError, ET.ParseError, zipfile.BadZipFile, EOFError, zlib.error) as exc:
        report["blockers"].append(str(exc) or type(exc).__name__)
    audit = args.out / "audit.json"
    audit_tmp = args.out / ".audit-pending"
    published = False
    try:
        if report["blockers"]:
            report["status"] = "blocked"
            report.pop("archive", None)
            report.pop("archive_sha256", None)
        audit_tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if report["status"] == "verified":
            staging.rename(output)
            published = True
        audit_tmp.rename(audit)
    except OSError as exc:
        if published:
            output.unlink(missing_ok=True)
        print(f"Output failed: {exc}", file=sys.stderr)
        return 2
    finally:
        staging.unlink(missing_ok=True)
        audit_tmp.unlink(missing_ok=True)
    if published:
        print(f"Verified {len(report['members'])} ROM members: {output} (audit: {audit})")
        return 0
    for problem in report["blockers"]:
        print(problem, file=sys.stderr)
    print(f"Audit: {audit}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
