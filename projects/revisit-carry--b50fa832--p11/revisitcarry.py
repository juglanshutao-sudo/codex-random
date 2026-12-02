#!/usr/bin/env python3
"""Resolve selected WARC record IDs and export their verified payload origins."""
import argparse
import base64
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit
import zlib

CHUNK = 256 * 1024
HEADER_LIMIT = 256 * 1024
PROFILES = {f"http://netpreserve.org/warc/{version}/revisit/identical-payload-digest"
            for version in ("1.0", "1.1")}
SINGLE = {"content-length", "content-type", *("warc-" + field for field in
          ("type", "record-id", "date", "target-uri", "refers-to", "refers-to-date",
           "refers-to-target-uri", "profile", "payload-digest", "segment-number", "truncated"))}


class ArchiveError(ValueError):
    pass


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def open_archive(path):
    with path.open("rb") as source:
        compressed = source.read(2) == b"\x1f\x8b"
        source.seek(0)
        if compressed:
            with gzip.GzipFile(fileobj=source) as stream:
                yield stream
        else:
            yield source


def chunks(stream, size):
    while size:
        data = stream.read(min(size, CHUNK))
        if not data:
            raise ArchiveError("short content block")
        size -= len(data)
        yield data


def header(stream, budget=HEADER_LIMIT, remaining=None):
    lines = []
    while True:
        cap = min(budget, remaining) if remaining is not None else budget
        if cap < 2:
            raise ArchiveError("header exceeds block or header size limit")
        line = stream.readline(cap + 1)
        if not line and not lines and remaining is None:
            return b""
        if len(line) > cap or not line.endswith(b"\r\n"):
            raise ArchiveError("incomplete or oversized CRLF header")
        lines.append(line)
        if line == b"\r\n":
            return b"".join(lines)
        budget -= len(line)
        if remaining is not None:
            remaining -= len(line)


def fields(raw):
    lines = raw[:-4].decode("utf-8").split("\r\n")
    if lines[0] not in ("WARC/1.0", "WARC/1.1"):
        raise ArchiveError("expected WARC/1.0 or WARC/1.1")
    result = {}
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        if not sep or not re.fullmatch("[A-Za-z0-9-]+", name):
            raise ArchiveError("malformed WARC field (folding is unsupported)")
        name = name.lower()
        if name in SINGLE and name in result:
            raise ArchiveError("duplicate WARC field " + name)
        result[name] = value.strip()
    return result


def uri(value):
    if value.startswith("<") and value.endswith(">"):
        value = value[1:-1]
    if re.search(r"[<>\s\x00-\x1f\x7f]", value) or not urlsplit(value).scheme:
        raise ArchiveError("invalid absolute URI " + repr(value))
    return value


def record_id(value):
    if not (value.startswith("<") and value.endswith(">")):
        raise ArchiveError("record ID must be an angle-bracketed absolute URI")
    return "<" + uri(value) + ">"


def date_key(value):
    match = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?Z", value)
    if not match:
        raise ArchiveError("invalid WARC UTC date " + repr(value))
    datetime.strptime(match[1], "%Y-%m-%dT%H:%M:%S")
    return match[1], (match[2] or "").rstrip("0")


def parse_digest(value):
    alg, _, encoded = value.partition(":")
    alg = alg.lower().replace("-", "")
    lengths = {"sha1": 20, "sha256": 32}
    if alg not in lengths:
        raise ArchiveError("unsupported payload digest algorithm")
    size = lengths[alg]
    if len(encoded) == size * 2 and re.fullmatch("[a-fA-F0-9]+", encoded):
        return alg, encoded.lower()
    if not re.fullmatch("[A-Za-z2-7]+=*", encoded):
        raise ArchiveError("invalid payload digest encoding")
    unpadded = encoded.upper().rstrip("=")
    padded = unpadded + "=" * (-len(unpadded) % 8)
    if encoded.endswith("=") and encoded.upper() != padded:
        raise ArchiveError("invalid payload digest padding")
    raw = base64.b32decode(padded)
    if len(raw) != size or base64.b32encode(raw).decode().rstrip("=") != unpadded:
        raise ArchiveError("invalid payload digest length or padding bits")
    return alg, raw.hex()


@dataclass
class Record:
    rid: str
    fields: dict
    source: str
    offset: int
    length: int
    sha256: str
    target: str
    date: tuple
    declared: tuple | None
    hashes: dict
    body_offset: int
    body_length: int
    issue: str

    @property
    def kind(self):
        return self.fields["warc-type"]

    def location(self):
        return {"id": self.rid, "source": self.source, "offset": self.offset}


def response_framing(http, size):
    """Validate the framing that can be established from a standalone HTTP response."""
    status, *headers = http[:-4].split(b"\r\n")
    match = re.fullmatch(rb"HTTP/1\.\d ([0-9]{3})(?: [^\r\n]*)?", status)
    if not match:
        return "unsupported HTTP status line"
    code = int(match[1])
    lengths = set()
    for line in headers:
        name, sep, value = line.partition(b":")
        if not sep or not re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name):
            return "malformed or folded HTTP header"
        if name.lower() == b"transfer-encoding":
            return "HTTP transfer coding unsupported"
        if name.lower() == b"content-length":
            for part in value.split(b","):
                part = part.strip(b" \t")
                if not re.fullmatch(rb"[0-9]+", part):
                    return "invalid HTTP Content-Length"
                lengths.add(part.lstrip(b"0") or b"0")
    if len(lengths) > 1:
        return "conflicting HTTP Content-Length fields"
    if code < 200 or code == 204:
        if lengths or size:
            return "HTTP status forbids a content length or body"
    elif code == 304:
        if size:
            return "HTTP 304 cannot carry a body"
    elif (code == 205 and size) or (lengths and str(size).encode() not in lengths):
        return "HTTP Content-Length or status disagrees with stored body length"
    return ""


def scan(path, source):
    with open_archive(path) as stream:
        while True:
            start = stream.tell()
            raw = header(stream)
            if not raw:
                return
            f = fields(raw)
            for key in ("warc-record-id", "warc-date", "warc-type", "content-length"):
                if not f.get(key):
                    raise ArchiveError(f"{path.name}@{start}: missing {key}")
            if not re.fullmatch("[0-9]+", f["content-length"]):
                raise ArchiveError("invalid WARC Content-Length")
            size = int(f["content-length"])
            rid = record_id(f["warc-record-id"])
            date = date_key(f["warc-date"])
            target = uri(f["warc-target-uri"]) if "warc-target-uri" in f else ""
            kind = f["warc-type"]
            checksum = hashlib.sha256(raw)
            issue = ""
            declared = None
            if "warc-payload-digest" in f and kind in ("response", "revisit"):
                try:
                    declared = parse_digest(f["warc-payload-digest"])
                except ValueError as exc:
                    issue = str(exc)
            if "warc-segment-number" in f or kind == "continuation":
                issue = "segmented records unsupported"
            http = b""
            if kind in ("response", "revisit"):
                if not target:
                    issue = "missing WARC-Target-URI"
                if size and f.get("content-type", "").split(";")[0].lower().strip() == "application/http":
                    http = header(stream, remaining=size)
                    checksum.update(http)
                    if not re.match(rb"HTTP/1\.\d [0-9]{3}(?: |\r\n)", http):
                        issue = "unsupported HTTP status line"
                    if kind == "response":
                        issue = response_framing(http, size - len(http)) or issue
                elif kind == "response" or size:
                    issue = "expected application/http response"
            if kind == "response" and "warc-truncated" in f:
                issue = "truncated response cannot certify complete payload"
            rest = size - len(http)
            if kind == "revisit" and rest:
                issue = "identical-payload revisit contains unexpected body bytes"
            body_offset = stream.tell()
            digests = {a: hashlib.new(a) for a in ("sha1", "sha256")} if kind == "response" else {}
            for data in chunks(stream, rest):
                checksum.update(data)
                for h in digests.values():
                    h.update(data)
            trailer = stream.read(4)
            if trailer != b"\r\n\r\n":
                raise ArchiveError(f"{path.name}@{start}: missing WARC record terminator")
            checksum.update(trailer)
            hashes = {a: h.hexdigest() for a, h in digests.items()}
            if kind == "response" and declared and hashes[declared[0]] != declared[1]:
                issue = "origin payload bytes disagree with declared digest"
            yield Record(rid, f, source, start, stream.tell() - start, checksum.hexdigest(),
                         target, date, declared, hashes, body_offset, rest, issue)


class Index:
    def __init__(self, paths):
        self.paths = {}
        self.by_id = defaultdict(list)
        self.by_capture = defaultdict(list)
        self.by_digest = defaultdict(list)
        self.source_info = {}
        for path in sorted({Path(p).resolve() for p in paths}):
            checksum = hash_file(path)
            source = path.name + "@" + checksum
            if source in self.paths:
                continue
            self.paths[source] = path
            count = 0
            for r in scan(path, source):
                self.by_id[r.rid].append(r)
                self.by_capture[r.target, r.date].append(r)
                if r.kind == "response":
                    for alg, value in r.hashes.items():
                        self.by_digest[r.target, alg, value].append(r)
                count += 1
            self.source_info[source] = {"file": path.name, "sha256": checksum, "records": count}


class Issue(Exception):
    def __init__(self, code, detail, candidates=()):
        self.data = {"code": code, "detail": detail}
        if candidates:
            self.data["candidates"] = sorted((r.location() for r in candidates),
                                              key=lambda row: (row["id"], row["source"], row["offset"]))


def unique(candidates, what):
    if not candidates:
        raise Issue("missing", what)
    if len(candidates) != 1:
        raise Issue("ambiguous", what, candidates)
    return candidates[0]


def candidates(index, current):
    f = current.fields
    if f.get("warc-profile") not in PROFILES:
        raise Issue("unsupported", "unsupported or missing WARC-Profile")
    if not current.declared:
        raise Issue("invalid", "missing payload digest on revisit")
    alg, value = current.declared
    explicit = f.get("warc-refers-to")
    target = f.get("warc-refers-to-target-uri")
    date = f.get("warc-refers-to-date")
    if (target is None) != (date is None):
        raise Issue("invalid", "incomplete target/date reference")
    try:
        pair = (uri(target), date_key(date)) if target is not None else None
        if explicit is not None:
            dest = unique(index.by_id[record_id(explicit)], "WARC-Refers-To")
            if pair and (dest.target, dest.date) != pair:
                raise Issue("conflict", "explicit record ID disagrees with target/date", [dest])
            return [dest], "record-id"
        if pair:
            rows = [r for r in index.by_capture[pair] if r.kind in ("response", "revisit")]
            if not rows:
                raise Issue("missing", "target/date capture")
            return rows, "target-date-digest"
        rows = [r for r in index.by_digest[current.target, alg, value] if r.date < current.date]
        return [unique(rows, "earlier same-target response with matching payload bytes")], "prior-target-digest"
    except ValueError as exc:
        raise Issue("invalid", str(exc)) from exc


def evaluate(index, current):
    """Yield possible next records; the caller supplies their verified terminal records."""
    if current.issue:
        raise Issue("invalid", current.issue, [current])
    if current.kind != "revisit":
        return current, None
    rows, method = candidates(index, current)
    alg, value = current.declared
    matches = []
    origins = {}
    for dest in rows:
        if dest.kind not in ("response", "revisit"):
            raise Issue("unsupported", "reference is neither a response nor a revisit", [dest])
        # A comparable digest can rule out a tuple candidate without opening its chain.
        # Different algorithms are incomparable until the terminal bytes are available.
        if method == "target-date-digest":
            if dest.kind == "response" and dest.hashes.get(alg) != value:
                continue
            if dest.kind == "revisit" and dest.declared and dest.declared[0] == alg and dest.declared[1] != value:
                continue
        unique(index.by_id[dest.rid], "duplicate destination ID")
        original = yield dest
        if original.hashes.get(alg) == value:
            matches.append(dest)
            origins[dest.rid] = original
    if not matches:
        raise Issue("conflict", "revisit digest disagrees with terminal payload bytes", rows)
    dest = unique(matches, "target/date and verified payload digest")
    return origins[dest.rid], {"from": current.rid, "to": dest.rid, "method": method}


def resolve(index, seeds):
    # A memoized explicit stack resolves candidate dependencies. Speculatively evaluated
    # candidates become output members only if the selected edge reaches them.
    memo = {}
    records = {}
    edges = {}
    origins = {}
    errors = []
    for seed in sorted(set(seeds)):
        stack = []
        active = set()
        try:
            root = unique(index.by_id[seed], "seed ID")
            if seed not in memo:
                stack.append((root, evaluate(index, root)))
                active.add(seed)
            answer = None
            while stack:
                item, evaluator = stack[-1]
                try:
                    child = evaluator.send(answer)
                except StopIteration as done:
                    memo[item.rid] = done.value
                    answer = done.value[0]
                    active.remove(item.rid)
                    stack.pop()
                    continue
                if child.rid in active:
                    raise Issue("cycle", "revisit dependency cycle", [child])
                if child.rid in memo:
                    answer = memo[child.rid][0]
                else:
                    stack.append((child, evaluate(index, child)))
                    active.add(child.rid)
                    answer = None
            current = root
            while current.rid not in records:
                original, edge = memo[current.rid]
                records[current.rid] = current
                origins[current.rid] = original.rid
                if not edge:
                    break
                edges[current.rid] = edge
                current = index.by_id[edge["to"]][0]
        except Issue as exc:
            errors.append({"seed": seed, "path": [r.rid for r, _ in stack], **exc.data})
    return records, edges, origins, errors


def read_seeds(path):
    rows = sorted({record_id(line.strip()) for line in path.read_text().splitlines()
                   if line.strip() and not line.lstrip().startswith("#")})
    if not rows:
        raise ArchiveError("no seed IDs")
    return rows


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def export(paths, seeds_path, out):
    if out.exists():
        raise ArchiveError("output path already exists")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".revisitcarry-", dir=out.parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        report = {"schema": "revisitcarry/1", "status": "unresolved"}
        try:
            seeds = read_seeds(seeds_path)
            index = Index(paths)
            records, edges, origins, errors = resolve(index, seeds)
            report.update(seeds=seeds, sources=index.source_info, errors=errors)
            if not errors:
                rows = []
                archive = stage / "subset.warc.gz"
                with archive.open("wb") as output:
                    grouped = defaultdict(list)
                    for rec in records.values():
                        grouped[rec.source].append(rec)
                    for src in sorted(grouped):
                        with open_archive(index.paths[src]) as stream:
                            for rec in sorted(grouped[src], key=lambda r: r.offset):
                                stream.seek(rec.offset)
                                offset = output.tell()
                                copied = hashlib.sha256()
                                with gzip.GzipFile(fileobj=output, mode="wb", filename="", mtime=0) as gz:
                                    for data in chunks(stream, rec.length):
                                        gz.write(data)
                                        copied.update(data)
                                if copied.hexdigest() != rec.sha256:
                                    raise ArchiveError("source record changed between passes")
                                rows.append({**rec.location(), "bytes": rec.length, "type": rec.kind,
                                             "role": "seed" if rec.rid in seeds else "dependency",
                                             "record_sha256": rec.sha256, "origin": origins[rec.rid],
                                             "member_offset": offset, "member_bytes": output.tell() - offset})
                report.update(status="ready", records=rows, edges=[edges[k] for k in sorted(edges)],
                              archive_sha256=hash_file(archive))
        except (ValueError, OSError, EOFError, zlib.error) as exc:
            (stage / "subset.warc.gz").unlink(missing_ok=True)
            report["errors"] = [{"code": "input", "detail": str(exc)}]
        dump(stage / "manifest.json", report)
        stage.rename(out)
        print(f"{report['status']}: {out / 'manifest.json'}")
        return 0 if report["status"] == "ready" else 2


def verify(bundle):
    m = json.loads((bundle / "manifest.json").read_bytes())
    archive = bundle / "subset.warc.gz"
    if m["schema"] != "revisitcarry/1" or m["status"] != "ready" or m["archive_sha256"] != hash_file(archive):
        raise ArchiveError("bundle status, schema or archive checksum disagrees")
    index = Index([archive])
    records, edges, origins, errors = resolve(index, m["seeds"])
    listed = m["records"]
    if errors or len(listed) != len(records) or set(records) != set(index.by_id):
        raise ArchiveError("standalone dependency closure disagrees")
    if [edges[k] for k in sorted(edges)] != m["edges"]:
        raise ArchiveError("dependency edges disagree")
    pos = 0
    seen = set()
    with archive.open("rb") as members:
        for row in listed:
            rid = row["id"]
            r = records[rid]
            if (rid in seen or row["record_sha256"] != r.sha256 or row["origin"] != origins[rid]
                    or row["type"] != r.kind or row["bytes"] != r.length
                    or row["role"] != ("seed" if rid in m["seeds"] else "dependency")
                    or row["member_offset"] != pos or row["member_bytes"] <= 0
                    or row["source"] not in m["sources"] or row["offset"] < 0):
                raise ArchiveError("record manifest mismatch")
            # Check this individual gzip member maps precisely to the advertised raw record.
            decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
            h = hashlib.sha256()
            for block in chunks(members, row["member_bytes"]):
                while block:
                    h.update(decoder.decompress(block, CHUNK))
                    block = decoder.unconsumed_tail
                    if decoder.unused_data:
                        raise ArchiveError("gzip member range crosses a boundary")
            if not decoder.eof or h.hexdigest() != r.sha256:
                raise ArchiveError("gzip member mismatch")
            pos += row["member_bytes"]
            seen.add(rid)
    if pos != archive.stat().st_size:
        raise ArchiveError("gzip member lengths disagree")
    return index, records, origins


def audit(bundle, seeds_path, paths):
    """Reconstruct the expected closure from the caller's original collection and IDs."""
    seeds = read_seeds(seeds_path)
    original = Index(paths)
    records, edges, origins, errors = resolve(original, seeds)
    if errors:
        return {"status": "unresolved", "errors": errors}
    _, delivered, _ = verify(bundle)
    m = json.loads((bundle / "manifest.json").read_bytes())
    if m["seeds"] != seeds:
        raise ArchiveError("manifest seeds disagree with independent seed file")
    if set(records) != set(delivered):
        raise ArchiveError("delivered IDs disagree with original collection closure")
    if m["sources"] != original.source_info:
        raise ArchiveError("source file names, checksums or record counts disagree")
    if m["edges"] != [edges[k] for k in sorted(edges)]:
        raise ArchiveError("original collection selected different dependency edges")
    rows = []
    for row in m["records"]:
        rid = row["id"]
        rec = records[rid]
        if (row["source"] != rec.source or row["offset"] != rec.offset or row["bytes"] != rec.length
                or row["record_sha256"] != rec.sha256 or row["origin"] != origins[rid]):
            raise ArchiveError(f"source provenance disagrees for {rid}")
        rows.append({**rec.location(), "record_sha256": rec.sha256, "origin": origins[rid]})
    return {"status": "verified", "seeds": seeds, "archive_sha256": m["archive_sha256"],
            "source_count": len(original.paths), "verified_records": sorted(rows, key=lambda row: row["id"])}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    exp = sub.add_parser("export", help="build a new bundle directory or a failure manifest")
    exp.add_argument("sources", nargs="+", type=Path)
    exp.add_argument("--seeds", required=True, type=Path)
    exp.add_argument("--out", required=True, type=Path)
    check = sub.add_parser("verify", help="check member boundaries, record identity and offline resolution")
    check.add_argument("bundle", type=Path)
    trace = sub.add_parser("audit", help="verify selection and provenance against the original collection")
    trace.add_argument("bundle", type=Path)
    trace.add_argument("sources", nargs="+", type=Path)
    trace.add_argument("--seeds", required=True, type=Path)
    payload = sub.add_parser("payload", help="recover the selected capture's archived HTTP body bytes")
    payload.add_argument("bundle", type=Path)
    payload.add_argument("--id", required=True)
    payload.add_argument("--out", required=True, type=Path)
    args = p.parse_args(argv)
    try:
        if args.command == "export":
            return export(args.sources, args.seeds, args.out)
        if args.command == "audit":
            report = audit(args.bundle, args.seeds, args.sources)
            print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
            return 0 if report["status"] == "verified" else 2
        index, records, origins = verify(args.bundle)
        if args.command == "verify":
            print(f"verified {len(records)} records, {sum(r.kind == 'revisit' for r in records.values())} revisits")
            return 0
        record = records[origins[record_id(args.id)]]
        if record.kind != "response":
            raise ArchiveError("selected record has no supported HTTP payload")
        with open_archive(index.paths[record.source]) as src:
            src.seek(record.body_offset)
            with args.out.open("xb") as out:
                for piece in chunks(src, record.body_length):
                    out.write(piece)
        print(f"{record.body_length} bytes, sha256 {record.hashes['sha256']}")
        return 0
    except (ValueError, KeyError, TypeError, OSError, EOFError, zlib.error) as exc:
        if args.command == "audit":
            print(json.dumps({"status": "mismatch", "detail": str(exc)}, ensure_ascii=False, sort_keys=True))
            return 2
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
