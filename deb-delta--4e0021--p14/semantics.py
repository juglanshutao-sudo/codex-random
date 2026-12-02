"""Compare the control declarations to immutable package contents."""
from collections import defaultdict
import re

from archives import InputError, root_path


def physical_lines(data, errors="strict"):
    """Split LF-delimited Debian records while retaining non-ASCII filename bytes."""
    if not data:
        return []
    lines = data.decode("utf-8", errors).removesuffix("\n").split("\n")
    return [line.removesuffix("\r") for line in lines]


def control_fields(data):
    values = {}
    key = None
    for line in physical_lines(data.rstrip(b"\n")):
        if line.startswith((" ", "\t")) and key:
            values[key] += "\n" + line
            continue
        match = re.fullmatch(r"([!-9;-~]+):[ \t]*(.*)", line)
        if not match:
            raise InputError(f"invalid control field line {line[:100]!r}")
        key = match[1].lower()
        if key in values:
            raise InputError(f"duplicate control field {key!r}")
        values[key] = match[2]
    for required in ("package", "version", "architecture"):
        if not values.get(required):
            raise InputError(f"missing control field {required!r}")
    return values


def audit(package):
    files = package.tars["control"].files
    try:
        fields = control_fields(files["/control"])
    except ValueError as error:
        raise InputError(f"{package.path!r} control.tar:/control: {error}") from error
    by_path = defaultdict(list)
    digests = {}
    issues = []
    for (path, occurrence), entry in package.tars["data"].entries.items():
        by_path[path].append(entry)
        digest = entry.get("md5")
        if entry["type"] == "hardlink":
            target = root_path(entry["target"])
            digest = digests.get(target) if len(by_path[target]) == 1 else None
        digests[path] = digest
        if occurrence == 2:
            issues.append(dict(source="data.tar", path=path, issue="duplicate-payload-path"))

    def records(file):
        return physical_lines(files.get("/" + file, b""), "surrogateescape")

    checks = []
    listed = set()
    for i, line in enumerate(records("md5sums"), 1):
        match = re.fullmatch(r"([0-9a-fA-F]{32})  (.+)", line)
        if not match or line.endswith((" ", "\t", "\r", "\v", "\f")):
            issues.append(dict(source="md5sums", line=i, issue="malformed-line"))
            continue
        try:
            path = root_path(match[2].removeprefix("/"))
        except InputError:
            issues.append(dict(source="md5sums", line=i, issue="invalid-path"))
            continue
        members = by_path.get(path, [])
        actual = digests.get(path)
        expected = match[1].lower()
        if path in listed:
            issues.append(dict(source="md5sums", path=path, line=i, issue="duplicate-declaration"))
        listed.add(path)
        if len(members) > 1:
            status = "ambiguous-path"
        elif not members:
            status = "missing-path"
        elif actual is None:
            status = "unresolved-hardlink" if members[0]["type"] == "hardlink" else "non-regular-path"
        else:
            status = "match" if expected == actual else "mismatch"
        checks.append(dict(path=path, line=i, expected=expected, actual=actual if len(members) == 1 else None, status=status))
        if status != "match":
            issues.append(dict(source="md5sums", path=path, line=i, issue=status))

    conffiles = {}
    for i, line in enumerate(records("conffiles"), 1):
        line = line.rstrip(" \t\r\v\f")
        mode = "managed"
        if line.startswith("remove-on-upgrade") and line[17:18] in (" ", "\t"):
            mode, line = "remove-on-upgrade", line[18:].lstrip(" \t")
        try:
            if not line.startswith("/"):
                raise InputError("conffile must have absolute path")
            path = root_path(line[1:])
        except InputError:
            issues.append(dict(source="conffiles", line=i, issue="invalid-declaration"))
            continue
        if path in conffiles:
            issues.append(dict(source="conffiles", line=i, path=path, issue="duplicate-declaration"))
        members = by_path.get(path, [])
        status = "valid"
        if len(members) > 1:
            status = "ambiguous-path"
        elif mode == "remove-on-upgrade" and members:
            status = "removal-target-present"
        elif mode == "managed":
            if not members:
                status = "declared-path-absent"
            elif members[0]["type"] not in ("file", "hardlink"):
                status = "non-regular-path"
        if status != "valid":
            issues.append(dict(source="conffiles", path=path, line=i, issue=status))
        conffiles[path] = dict(mode=mode, line=i, status=status)
    unchecked = sorted(path for path, entries in by_path.items() if path not in listed and
                       any(entry["type"] in ("file", "hardlink", "contiguous") for entry in entries))
    return dict(fields=fields, conffiles=conffiles, md5sums=dict(present="/md5sums" in files,
                checks=checks, unlisted_paths=unchecked), issues=issues)


def checksum_transitions(audits):
    """Join usable declaration rows by path. Preserve evidence when policy cannot infer repair."""
    indexes = []
    for audit_result in audits:
        manifest = audit_result["md5sums"]
        rows_by_path = defaultdict(list)
        for row in manifest["checks"]:
            rows_by_path[row["path"]].append(row)
        indexes.append((manifest["present"], rows_by_path))

    def evidence(index, path):
        present, rows_by_path = index
        rows = rows_by_path.get(path, [])
        if len(rows) > 1:
            status = "duplicate-declaration"
        elif rows:
            status = rows[0]["status"]
        else:
            status = "undeclared" if present else "manifest-absent"
        return dict(status=status, rows=rows)

    transitions = []
    for path in sorted(indexes[0][1].keys() | indexes[1][1].keys()):
        old, new = (evidence(index, path) for index in indexes)
        before, after = old["status"], new["status"]
        if before == after:
            # Only line positions drift when the same declarations are reordered.
            def facts(side):
                return sorted((row["status"], row["expected"], row["actual"] or "") for row in side["rows"])
            if before == "match" or facts(old) == facts(new):
                continue
            change = "evidence-changed"
        elif (before, after) == ("mismatch", "match"):
            change = "repaired-mismatch"
        elif (before, after) == ("match", "mismatch"):
            change = "introduced-mismatch"
        elif after == "mismatch":
            change = "newly-observed-mismatch"
        elif before == "mismatch":
            change = "mismatch-no-longer-verifiable"
        elif after == "match":
            change = "verification-gained"
        elif before == "match":
            change = "verification-lost"
        else:
            change = "status-changed"
        transitions.append(dict(path=path, change=change, left=old, right=new))
    return transitions
