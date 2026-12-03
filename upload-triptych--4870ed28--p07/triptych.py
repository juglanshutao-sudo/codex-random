#!/usr/bin/env python3
"""Inspect Debian 1.8 upload manifests. No network or third-party packages."""
import argparse
from collections import defaultdict
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import sys

FIELDS = {
    "Files": "md5",
    "Checksums-Sha1": "sha1",
    "Checksums-Sha256": "sha256",
    "Checksums-Md5": "md5",
    "Checksums-Sha224": "sha224",
    "Checksums-Sha384": "sha384",
    "Checksums-Sha512": "sha512",
}
REQUIRED = tuple(FIELDS)[:3]
CANONICAL = {field.lower(): field for field in FIELDS}
NAME = re.compile(r"[0-9a-zA-Z][-+:.,=0-9a-zA-Z_~]+")
START = "-----BEGIN PGP SIGNED MESSAGE-----"
SIGNATURE = "-----BEGIN PGP SIGNATURE-----"
END = "-----END PGP SIGNATURE-----"
MAX_MANIFEST = 16 * 1024 * 1024


class ManifestError(ValueError):
    pass


def load_manifest(path, keyring=None):
    # Non-blocking open also lets us reject a FIFO supplied as the manifest.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise ManifestError("manifest is not a regular file")
        raw = stream.read(MAX_MANIFEST + 1)
        if len(raw) > MAX_MANIFEST:
            raise ManifestError("manifest exceeds 16 MiB")
        if fingerprint(before) != fingerprint(os.fstat(fd)) or len(raw) != before.st_size:
            raise ManifestError("manifest changed while reading")
    data = raw.decode("utf-8").replace("\r\n", "\n")
    if re.search(r"[\x00-\x08\x0b-\x1f\x7f]", data):
        raise ManifestError("control character in manifest")
    lines = list(enumerate(data.split("\n"), 1))
    if lines[0][1] != START:
        if keyring is not None:
            raise ManifestError("keyring verification requires a cleartext-signed manifest")
        return "unsigned", lines

    # The signature is opaque. Check only the envelope boundaries.
    index = 1
    while index < len(lines) and lines[index][1]:
        if not re.fullmatch(r"Hash: [A-Za-z0-9, -]+", lines[index][1]):
            raise ManifestError(f"line {index + 1}: invalid cleartext header")
        index += 1
    body = []
    for number, line in lines[index + 1:]:
        if line == SIGNATURE:
            break
        if line.startswith("- "):
            line = line[2:]
        elif line.startswith("-"):
            raise ManifestError(f"line {number}: unescaped dash")
        body.append((number, line))
    else:
        raise ManifestError("missing signature block")
    remaining = [value for _, value in lines[number:]]
    if END not in remaining:
        raise ManifestError("unfinished signature block")
    end = remaining.index(END)
    if not any(remaining[:end]) or any(remaining[end + 1:]):
        raise ManifestError("empty signature block or trailing data")
    if keyring is None:
        return "cleartext-envelope-unverified", body

    # Use the exact snapshot read above. Parse only sqv's authenticated output.
    # A private directory keeps the newly created output file inaccessible to
    # other users; sqv will refuse to overwrite an existing path.
    with tempfile.TemporaryDirectory() as folder:
        verified = Path(folder) / "authenticated"
        result = subprocess.run(
            ["sqv", "--cleartext", "--keyring", str(keyring.resolve()),
             "--output", str(verified), "/dev/stdin"],
            input=raw, capture_output=True, check=False)
        if result.returncode:
            detail = result.stderr.decode("utf-8", errors="replace").strip()
            raise ManifestError(f"signature verification failed: {detail}")
        plaintext = verified.read_bytes().decode("utf-8").replace("\r\n", "\n")
    # Cleartext signatures ignore end-of-line blanks. Compare canonical lines
    # before using their positions to map authenticated bytes to source lines.
    canonical = plaintext.split("\n")
    if canonical and canonical[-1] == "" and len(canonical) == len(body) + 1:
        canonical.pop()
    if [line.rstrip(" \t") for line in canonical] != [line.rstrip(" \t") for _, line in body]:
        raise ManifestError("verified body does not match the cleartext envelope")
    return "cleartext-signature-verified", [(number, value) for (number, _), value in zip(body, canonical)]


def parse_lines(lines):
    fields = defaultdict(list)
    seen = set()
    issues = []
    current = None
    ended = False
    for number, line in lines:
        if not line.strip(" \t"):
            ended = bool(seen)
            continue
        if ended:
            raise ManifestError(f"line {number}: expected a single stanza")
        if line[0] in " \t":
            if not current:
                raise ManifestError(f"line {number}: continuation without field")
            fields[current].append((number, line.strip(" \t")))
            continue
        match = re.fullmatch(r"([!-9;-~]+):(.*)", line)
        if not match or line[0] in "#-":
            raise ManifestError(f"line {number}: invalid field header")
        current, value = match.groups()
        current = current.lower()
        if current in seen:
            issues.append(f"line {number}: duplicate field {current}")
        seen.add(current)
        field_rows = fields[current]
        if value.strip(" \t"):
            if current in CANONICAL:
                issues.append(f"line {number}: {current} requires continuation rows")
            field_rows.append((number, value.strip(" \t")))
    if [value for _, value in fields.get("format", [])] != ["1.8"]:
        issues.append("expected Format 1.8")
    for field in seen:
        if field.startswith("checksums-") and field not in CANONICAL:
            issues.append(f"unsupported checksum field {field}")
    return fields, sorted(issues)


def read_rows(fields, issues):
    artifacts = defaultdict(list)
    active = [f for f in FIELDS if f in REQUIRED or f.lower() in fields]
    for field in active:
        values = fields.get(field.lower())
        if not values:
            issues.append(f"missing or empty field {field}")
            continue
        algorithm = FIELDS[field]
        length = hashlib.new(algorithm, usedforsecurity=False).digest_size * 2
        for number, text in values:
            parts = re.split(r"[ \t]+", text)
            if len(parts) != (5 if field == "Files" else 3):
                issues.append(f"line {number}: wrong column count for {field}: {text!r}")
                continue
            digest, size, *metadata, name = parts
            if not NAME.fullmatch(name):
                issues.append(f"line {number}: rejected filename {name!r}")
                continue
            row = dict(field=field, line=number, algorithm=algorithm, digest=None, size=None)
            problems = []
            if re.fullmatch(rf"[0-9a-f]{{{length}}}", digest):
                row["digest"] = digest
            else:
                problems.append(f"invalid {algorithm} digest")
            # A Linux regular file offset fits in 63 bits. Bound int conversion.
            digits = size.lstrip("0") or "0"
            if re.fullmatch(r"[0-9]+", size) and len(digits) <= 19 and int(digits) <= 2**63 - 1:
                row["size"] = int(digits)
            else:
                problems.append("invalid size")
            if problems:
                row.update(raw=text, problems=problems)
            if metadata:
                row.update(section=metadata[0], priority=metadata[1])
            artifacts[name].append(row)
    return active, artifacts


def fingerprint(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def measure(directory, name, algorithms):
    """Hash bytes through one descriptor, checking identity before publishing."""
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(name, flags, dir_fd=directory)
    try:
        initial = os.fstat(fd)
        if not stat.S_ISREG(initial.st_mode):
            raise ValueError("not a regular file")
        digests = {a: hashlib.new(a, usedforsecurity=False) for a in sorted(algorithms)}
        size = 0
        while size < initial.st_size:
            block = os.read(fd, min(1024 * 1024, initial.st_size - size))
            if not block:
                break
            for h in digests.values():
                h.update(block)
            size += len(block)
        current = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if (size != initial.st_size or os.read(fd, 1) or
                fingerprint(initial) != fingerprint(current) or
                fingerprint(initial) != fingerprint(os.fstat(fd))):
            raise ValueError("artifact changed while reading")
        return {"size": size, "digests": {a: h.hexdigest() for a, h in digests.items()}}
    finally:
        os.close(fd)


def inspect_artifact(directory, name, rows, active):
    issues = [f'{r["field"]} line {r["line"]}: {problem}'
              for r in rows for problem in r.get("problems", [])]
    for field in active:
        lines = [r["line"] for r in rows if r["field"] == field]
        if not lines:
            issues.append(f"missing entry in {field}")
        elif len(lines) > 1:
            issues.append(f"duplicate entries in {field} on lines {lines}")
    if len({r["size"] for r in rows if r["size"] is not None}) > 1:
        issues.append("conflicting declared sizes")
    algorithms = {r["algorithm"] for r in rows}
    for algorithm in sorted(algorithms):
        if len({r["digest"] for r in rows if r["algorithm"] == algorithm and r["digest"] is not None}) > 1:
            issues.append(f"conflicting declared {algorithm} digests")
    actual = None
    try:
        actual = measure(directory, name, algorithms)
    except FileNotFoundError:
        issues.append("artifact missing or disappeared")
    except OSError as error:
        issues.append("symlink refused" if error.errno == errno.ELOOP else str(error))
    except ValueError as error:
        issues.append(str(error))
    if actual is not None:
        for row in rows:
            where = f'{row["field"]} line {row["line"]}'
            if row["size"] is not None and actual["size"] != row["size"]:
                issues.append(f"{where}: size mismatch")
            if row["digest"] is not None and actual["digests"][row["algorithm"]] != row["digest"]:
                issues.append(f"{where}: digest mismatch")
    return dict(name=name, declarations=rows, actual=actual, issues=issues)


def inspect(path, root, keyring=None):
    signature, body = load_manifest(path, keyring)
    fields, issues = parse_lines(body)
    active, grouped = read_rows(fields, issues)
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        artifacts = [inspect_artifact(directory, name, rows, active)
                     for name, rows in sorted(grouped.items())]
    finally:
        os.close(directory)
    ok = bool(artifacts) and not issues and not any(a["issues"] for a in artifacts)
    return dict(ok=ok, envelope=signature, fields=active, issues=issues, artifacts=artifacts)


def render(report):
    lines = [f'{"PASS" if report["ok"] else "FAIL"}  envelope={report["envelope"]}']
    lines += [f"! {issue}" for issue in report["issues"]]
    for item in report["artifacts"]:
        lines.append(f'\n{item["name"]}')
        for row in item["declarations"]:
            if "raw" in row:
                lines.append(f'  L{row["line"]} {row["field"]}  {row["raw"]}')
                continue
            extra = f' {row["section"]} {row["priority"]}' if "section" in row else ""
            lines.append(f'  L{row["line"]} {row["field"]}  {row["size"]} B  {row["digest"]}{extra}')
        actual = item["actual"]
        if actual:
            lines.append(f'  disk  {actual["size"]} B')
            lines.extend(f"    {a} {d}" for a, d in actual["digests"].items())
        lines += [f'  ! {issue}' for issue in item["issues"]]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="path to a Format 1.8 .changes")
    parser.add_argument("--root", type=Path, help="artifact directory (default: manifest directory)")
    parser.add_argument("--json", action="store_true", help="emit a structured report")
    parser.add_argument("--keyring", type=Path, help="require a valid cleartext signature using this public keyring (requires sqv)")
    args = parser.parse_args()
    try:
        report = inspect(args.manifest, args.root or args.manifest.parent, args.keyring)
    except (ManifestError, UnicodeError, OSError) as error:
        print(f"triptych: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("triptych: interrupted", file=sys.stderr)
        sys.exit(130)
