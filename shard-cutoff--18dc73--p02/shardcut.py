"""Exact top-k over immutable, paged, disjoint local shards. Python 3.10+."""
import argparse
import csv
import heapq
import json
import os
import struct
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

MAGIC = b"SHCUT01\n"
RECORD = struct.Struct(">qq")   # signed score and unique signed ID, both 64-bit
METHODS = ("full", "merge", "bound")  # original registered study
ALL_METHODS = (*METHODS, "hybrid")


def rank(row):
    return (-row[0], row[1])


def write_archive(path, shards, page_size):
    if page_size < 1:
        raise ValueError("page size must be positive")
    children, groups, seen = [], [], set()
    for name in sorted(shards):
        rows = list(shards[name])
        if not rows:
            continue
        if any(rank(a) > rank(b) for a, b in zip(rows, rows[1:])):
            raise ValueError(f"unsorted shard: {name}")
        for _, record_id in rows:
            if record_id in seen:
                raise ValueError(f"duplicate id: {record_id}")
            seen.add(record_id)
        children.append([name, len(rows), rows[0][0]])
        groups.append(rows)
    header = json.dumps({"page_size": page_size, "shards": children},
                        ensure_ascii=False, separators=(",", ":")).encode()
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(MAGIC + struct.pack(">Q", len(header)) + header)
            for rows in groups:
                for row in rows:
                    out.write(RECORD.pack(*row))
            out.flush()
            written = out.tell()
            os.link(tmp, path)  # exclusive publish, no partially written archive
        finally:
            tmp.unlink(missing_ok=True)
    return {"records_checked": len(seen), "shards": len(children),
            "order_pairs_checked": len(seen) - len(children),
            "directory_bytes_written": len(MAGIC) + 8 + len(header),
            "payload_bytes_written": len(seen) * RECORD.size,
            "archive_bytes_written": written}


@dataclass(frozen=True)
class Shard:
    name: str
    count: int
    maximum: int
    offset: int


class Archive:
    def __init__(self, source):
        self.source = source
        source.seek(0)
        if source.read(len(MAGIC)) != MAGIC:
            raise ValueError("unrecognized archive")
        header_size = struct.unpack(">Q", source.read(8))[0]
        self.file_bytes = os.fstat(source.fileno()).st_size
        if header_size > self.file_bytes - source.tell():
            raise ValueError("truncated archive header")
        header = json.loads(source.read(header_size))
        self.metadata_bytes = source.tell()
        self.page_size = header["page_size"]
        if type(self.page_size) is not int or self.page_size < 1:
            raise ValueError("invalid page size")
        self.shards = []
        offset = self.metadata_bytes
        names = set()
        for name, count, maximum in header["shards"]:
            if (not isinstance(name, str) or name in names or type(count) is not int
                    or count < 1 or type(maximum) is not int):
                raise ValueError("invalid shard directory")
            names.add(name)
            self.shards.append(Shard(name, count, maximum, offset))
            offset += count * RECORD.size
        if offset != self.file_bytes:
            raise ValueError("archive length differs from directory")


class Reader:
    def __init__(self, archive, trace):
        self.archive = archive
        self.consumed = [0] * len(archive.shards)
        self.pages = self.rows = 0
        self.trace = [] if trace else None

    def remaining(self, sid):
        return self.archive.shards[sid].count - self.consumed[sid]

    def page(self, sid):
        shard = self.archive.shards[sid]
        first = self.consumed[sid]
        count = min(self.archive.page_size, self.remaining(sid))
        if not count:
            raise ValueError("read beyond end of shard")
        stream = self.archive.source
        stream.seek(shard.offset + first * RECORD.size)
        payload = stream.read(count * RECORD.size)
        if len(payload) != count * RECORD.size:
            raise ValueError("short data page")
        rows = list(RECORD.iter_unpack(payload))
        self.consumed[sid] += count
        self.pages += 1
        self.rows += count
        if self.trace is not None:
            self.trace.append({"shard": shard.name, "first_row": first, "rows": count,
                               "first_score": rows[0][0], "last_score": rows[-1][0]})
        return rows


def full(reader, k):
    rows = []
    for sid in range(len(reader.consumed)):
        while reader.remaining(sid):
            rows.extend(reader.page(sid))
    return sorted(rows, key=rank)[:k], {"reason": "exhausted"}


def merge(reader, k):
    heads, pages = [], {}
    for sid in range(len(reader.consumed)):
        rows = reader.page(sid)
        pages[sid] = iter(rows)
        heapq.heappush(heads, (rank(next(pages[sid])), sid))
    result = []
    while heads:
        (negative_score, record_id), sid = heapq.heappop(heads)
        result.append((-negative_score, record_id))
        if len(result) == k:
            return result, {"reason": "sorted_heads", "kth": result[-1]}
        nxt = next(pages[sid], None)
        if nxt is None and reader.remaining(sid):
            pages[sid] = iter(reader.page(sid))
            nxt = next(pages[sid])
        if nxt is not None:
            heapq.heappush(heads, (rank(nxt), sid))
    return result, {"reason": "exhausted"}


def upper_bound(reader, k, quantum):
    # The heap stores the negative of the ceiling-rounded maximum.
    frontier = [((-s.maximum // quantum) * quantum, sid)
                for sid, s in enumerate(reader.archive.shards)]
    heapq.heapify(frontier)
    best = []  # min-heap ordered by score, then larger IDs as weaker candidates
    while frontier:
        upper = -frontier[0][0]
        if len(best) == k and best[0][0] > upper:
            break
        _, sid = heapq.heappop(frontier)
        rows = reader.page(sid)
        for score, record_id in rows:
            key = (score, -record_id)
            if len(best) < k:
                heapq.heappush(best, key)
            elif key > best[0]:
                heapq.heapreplace(best, key)
        if reader.remaining(sid):
            heapq.heappush(frontier, (-rows[-1][0], sid))
    result = [(score, -neg_id) for score, neg_id in sorted(best, reverse=True)]
    cert = {"reason": "strict_cutoff" if frontier else "exhausted",
            "kth_score": result[-1][0] if len(result) == k else None,
            "max_unread_upper": -frontier[0][0] if frontier else None,
            "remaining_shards": len(frontier)}
    return result, cert


def hybrid(reader, k, quantum):
    """Order unread page bounds and known row keys in the same priority queue."""
    page_event, row_event = 0, 1
    min_id = -(1 << 63)
    frontier = []
    buffers = {}
    for sid, shard in enumerate(reader.archive.shards):
        # Every record ranks at or after this optimistic (negative score, id).
        optimistic = ((-shard.maximum // quantum) * quantum, min_id)
        heapq.heappush(frontier, (optimistic, page_event, sid))
    result = []
    while frontier:
        key, event, sid = heapq.heappop(frontier)
        if event == page_event:
            buffers[sid] = iter(reader.page(sid))
        else:
            result.append((-key[0], key[1]))
            if len(result) == k:
                return result, {"reason": "settled_kth_key", "kth": result[-1]}
        row = next(buffers[sid], None)
        if row is not None:
            heapq.heappush(frontier, (rank(row), row_event, sid))
        elif reader.remaining(sid):
            # The last emitted key lower-bounds all successors in this sorted shard.
            heapq.heappush(frontier, (key, page_event, sid))
    return result, {"reason": "exhausted"}


def query(archive, k, quantum=1, method="bound", trace=False):
    if k < 1 or quantum < 1 or method not in ALL_METHODS:
        raise ValueError("k and quantum must be positive; choose full, merge, bound or hybrid")
    reader = Reader(archive, trace)
    if method == "bound":
        result, cert = upper_bound(reader, k, quantum)
    elif method == "hybrid":
        result, cert = hybrid(reader, k, quantum)
    elif method == "merge":
        result, cert = merge(reader, k)
    else:
        result, cert = full(reader, k)
    out = {"method": method, "k": k, "quantum": quantum, "top": result,
           "certificate": cert, "pages": reader.pages, "rows": reader.rows,
           "payload_bytes": reader.rows * RECORD.size,
           "metadata_bytes": archive.metadata_bytes,
           "opened_shards": sum(n > 0 for n in reader.consumed)}
    if trace:
        out["trace"] = reader.trace
    return out


def csv_shards(source):
    groups = defaultdict(list)
    table = csv.DictReader(source)
    columns = table.fieldnames or []
    if len(columns) != len(set(columns)):
        raise ValueError("duplicate CSV column")
    if not {"shard", "score", "id"}.issubset(columns):
        raise ValueError("CSV requires shard,score,id")
    for row in table:
        if None in row or None in row.values():
            raise ValueError(f"wrong column count at line {table.line_num}")
        if not row.get("shard"):
            raise ValueError(f"missing shard at line {table.line_num}")
        groups[row["shard"]].append((int(row["score"]), int(row["id"])))
    return groups


def pack_csv(csv_path, archive_path, page_size):
    with csv_path.open(encoding="utf-8", newline="") as stream:
        groups = csv_shards(stream)
        source_bytes = stream.buffer.tell()
    stats = write_archive(archive_path, groups, page_size)
    return {"input_bytes_read": source_bytes, **stats}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    pack = sub.add_parser("pack", help="pack CSV, preserving each shard's ranking order")
    pack.add_argument("csv", type=Path)
    pack.add_argument("archive", type=Path)
    pack.add_argument("--page-size", default=8, type=int)
    search = sub.add_parser("query", help="emit ranked pairs [score,id] and I/O counters")
    search.add_argument("archive", type=Path)
    search.add_argument("--k", type=int, required=True)
    search.add_argument("--quantum", type=int, default=1)
    search.add_argument("--method", choices=ALL_METHODS, default="bound")
    search.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    try:
        if args.cmd == "pack":
            print(json.dumps(pack_csv(args.csv, args.archive, args.page_size), indent=2))
        else:
            with args.archive.open("rb", buffering=0) as stream:
                print(json.dumps(query(Archive(stream), args.k, args.quantum,
                                       args.method, args.trace), indent=2))
    except (OSError, ValueError, KeyError, TypeError, struct.error) as error:
        parser.exit(2, f"shardcut: {error}\n")


if __name__ == "__main__":
    main()
