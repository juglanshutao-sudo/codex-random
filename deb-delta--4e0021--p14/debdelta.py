#!/usr/bin/env python3
"""Locate binary differences and inspect integrity declarations in two local .deb files."""
import argparse
import json
import sys

from archives import InputError, first_difference, read_package, sha
from semantics import audit, checksum_transitions

PHASES = {
    "/preinst": "before unpack", "/postinst": "configuration after unpack",
    "/prerm": "before removal", "/postrm": "after removal", "/config": "debconf configuration",
}


def changes(left, right, fields):
    return {k: [left.get(k), right.get(k)] for k in fields if left.get(k) != right.get(k)}


def order_change(left, right):
    common = set(left) & set(right)
    a = [k for k in left if k in common]
    b = [k for k in right if k in common]
    return next((dict(position=i, left=x, right=y) for i, (x, y) in enumerate(zip(a, b)) if x != y), None)


def compare(a, b):
    audits = [audit(a), audit(b)]
    results = []

    def add(kind, source, **details):
        results.append(dict(kind=kind, source=source, **details))

    for name in sorted(set(audits[0]["fields"]) | set(audits[1]["fields"])):
        vals = [x["fields"].get(name) for x in audits]
        if vals[0] != vals[1]:
            add("control-field", "control.tar:/control", field=name, values=vals)
    for path in sorted(set(audits[0]["conffiles"]) | set(audits[1]["conffiles"])):
        vals = [x["conffiles"].get(path, {}).get("mode") for x in audits]
        if vals[0] != vals[1]:
            add("conffile-declaration", "control.tar:/conffiles", path=path, values=vals)

    def ar_keys(pkg):
        return {(m["name"], m["occurrence"]) if m["role"] == "extra" else m["role"]: m for m in pkg.members}

    ar_a, ar_b = ar_keys(a), ar_keys(b)
    order = order_change(ar_a, ar_b)
    if order:
        add("ar-order", "ar", **order)
    for key in dict.fromkeys([*ar_a, *ar_b]):
        x, y = ar_a.get(key), ar_b.get(key)
        if x is None or y is None:
            add("ar-membership", "ar", member=key, values=[x, y])
            continue
        meta = changes(x, y, ("mtime", "uid", "gid", "mode"))
        if meta:
            add("ar-metadata", "ar", member=key, fields=meta, offsets=[x["header_offset"], y["header_offset"]])
        if x["role"] not in ("control", "data"):
            if x["sha256"] != y["sha256"]:
                add("ar-content", "ar", member=key, hashes=[x["sha256"], y["sha256"]])
            continue
        role = x["role"]
        t, u = a.tars[role], b.tars[role]
        same_tar = t.raw == u.raw
        if x["name"] != y["name"] or (same_tar and x["sha256"] != y["sha256"]):
            add("compression", role, members=[x["name"], y["name"]], decoded_equal=same_tar,
                hashes=[x["sha256"], y["sha256"]])
        if same_tar:
            continue
        start = len(results)
        order = order_change(t.entries, u.entries)
        if order:
            add("tar-order", role, **order)
        for k in sorted(set(t.entries) | set(u.entries)):
            old, new = t.entries.get(k), u.entries.get(k)
            path, occurrence = k
            loc = dict(path=path, occurrence=occurrence, header_offsets=[
                item["header_offset"] if item else None for item in (old, new)])
            desc = PHASES.get(path) if role == "control" else None
            if desc:
                loc["phase"] = desc
            if old is None or new is None:
                kind = "maintainer-script" if desc else "installed-path" if role == "data" else "control-entry"
                add(kind, role, **loc, operation="added" if new else "removed", entry=old or new)
                continue
            content = changes(old, new, ("sha256", "size"))
            install = changes(old, new, ("type", "mode", "uid", "gid", "target", "devmajor", "devminor"))
            metadata = changes(old, new, ("name", "mtime", "uname", "gname"))
            if desc and (content or install):
                add("maintainer-script", role, **loc, fields={**install, **content})
            else:
                if install:
                    add("installed-attributes" if role == "data" else "control-attributes", role, **loc, fields=install)
                if content:
                    if role == "data":
                        kind = "conffile-default" if any(
                            x["conffiles"].get(path, {}).get("mode") == "managed" for x in audits) else "installed-content"
                    else:
                        kind = "control-content"
                    add(kind, role, **loc, fields=content)
            if metadata:
                add("tar-metadata", role, **loc, fields=metadata)
        if len(results) == start:
            add("tar-encoding", role, first_decoded_difference=first_difference(t.raw, u.raw),
                note="Decoded tar bytes differ with equal indexed fields and order.")
    equal = a.raw == b.raw
    if not equal and not results:
        add("ar-encoding", "ar", note="Outer bytes differ with matching interpreted members and fields.")
    sources = []
    for pkg, inspected in zip((a, b), audits):
        sources.append(dict(path=pkg.path, sha256=sha(pkg.raw), bytes=len(pkg.raw), ar=pkg.members,
                            decoded={k: dict(sha256=sha(t.raw), bytes=len(t.raw), entries=len(t.entries))
                                     for k, t in pkg.tars.items()}, audit=inspected))
    return dict(schema="deb-delta/1", identical=equal, first_package_difference=first_difference(a.raw, b.raw),
                first_decoded_differences={r: first_difference(a.tars[r].raw, b.tars[r].raw) for r in a.tars},
                inputs=sources, findings=results, checksum_transitions=checksum_transitions(audits))


def human(report):
    lines = ["Deb Delta | " + ("byte-identical" if report["identical"] else "different package bytes")]
    for side, inp in zip(("left", "right"), report["inputs"]):
        fields = inp["audit"]["fields"]
        lines.append(f"{side}: {inp['path']!r}  {fields['package']!r} {fields['version']!r}  sha256 {inp['sha256']}")
        checks = inp["audit"]["md5sums"]
        status = "present" if checks["present"] else "absent"
        lines.append(f"  MD5 manifest {status}, {len(checks['checks'])} declarations, {len(checks['unlisted_paths'])} unlisted files")
        for issue in inp["audit"]["issues"]:
            lines.append("  integrity: " + json.dumps(issue, sort_keys=True))
        for check in checks["checks"]:
            if check["status"] == "mismatch":
                lines.append(f"    {check['path']!r}: declared {check['expected']}, computed {check['actual']}")
    if not report["identical"]:
        lines.append(f"First differing package byte: {report['first_package_difference']} (zero-based)")
    for item in report["checksum_transitions"]:
        sides = []
        for side in (item["left"], item["right"]):
            numbers = ",".join(str(row["line"]) for row in side["rows"]) or "none"
            sides.append(f"{side['status']} (md5sums lines {numbers})")
        lines.append(f"{item['change']}  {ascii(item['path'])}  {sides[0]} -> {sides[1]}")
    for row in report["findings"]:
        context = [row["source"]]
        if "path" in row:
            context.append(f"{row['path']}#{row.get('occurrence', 1)}")
        details = {k: v for k, v in row.items() if k not in ("kind", "source", "path", "occurrence")}
        lines.append(f"{row['kind']}  {ascii(' '.join(context))}  {json.dumps(details, sort_keys=True)}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--json", action="store_true", help="write a machine-readable report to stdout")
    args = parser.parse_args(argv)
    try:
        report = compare(read_package(args.left), read_package(args.right))
    except InputError as error:
        print(json.dumps({"error": str(error)}) if args.json else f"debdelta: {ascii(str(error))}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else human(report))
    return 0 if report["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
