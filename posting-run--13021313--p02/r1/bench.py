#!/usr/bin/env python3
"""Benchmark PR01 with individually verified Linux file-page residency (standard library)."""
import argparse
import csv
import ctypes as ct
import hashlib
import json
import mmap
import os
import platform
import random
import resource
import subprocess
import sys
import time
import unicodedata
from collections import Counter
from contextlib import ExitStack
from itertools import product
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
from posting import FORMATS, Index, encode

WIDTH = 1024
PAGE_SIZE = os.sysconf("SC_PAGE_SIZE")
CONDITIONS = tuple(product(FORMATS, ("hot", "cold")))
COLUMNS = (
    "round", "query_position", "condition_position", "query_id", "family", "terms_json",
    "codec", "cache", "cache_verified", "resident_pages", "total_pages", "resident_per_file_json",
    "pages_per_file_json", "advice_calls", "cache_error", "observed_elapsed_ns", "elapsed_ns",
    "minor_faults", "major_faults", "files", "file_bytes", "directory_header_bytes",
    "logical_payload_bytes", "hits", "exact_ordered_match",
)


def tokens(text):
    text = unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())
    start = None
    for i, char in enumerate(text):
        if char.isalpha():
            if start is None:
                start = i
        elif start is not None:
            yield text[start:i]
            start = None
    if start is not None:
        yield text[start:]


def read_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")


def hash_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_inputs(inputs, answer_path):
    vocab = read_json(inputs / "vocabulary.json")
    if (not isinstance(vocab, list) or not vocab or
            any(not isinstance(t, str) or list(tokens(t)) != [t] for t in vocab) or
            len(set(vocab)) != len(vocab)):
        raise ValueError("vocabulary must be a nonempty list of distinct normalized terms")
    postings = {term: [] for term in vocab}
    previous = -1
    count = 0
    with (inputs / "docs.jsonl").open(encoding="utf-8") as source:
        for count, line in enumerate(source, 1):
            doc = json.loads(line)
            doc_id = doc["id"]
            if type(doc_id) is not int or doc_id <= previous or not isinstance(doc["text"], str):
                raise ValueError(f"invalid document or non-increasing ID at line {count}")
            for term in set(tokens(doc["text"])):
                if term in postings:
                    postings[term].append(doc_id)
            previous = doc_id
    if not count:
        raise ValueError("empty document corpus")
    queries = read_json(inputs / "queries.json")
    answers = read_json(answer_path)
    if not isinstance(queries, list) or not queries or not isinstance(answers, dict):
        raise ValueError("expected nonempty query list and oracle object")
    known = set()
    for q in queries:
        qid, terms, family = q["id"], q["terms"], q["family"]
        if not isinstance(qid, str) or not qid or qid in known:
            raise ValueError("invalid or duplicated query id")
        if (not isinstance(terms, list) or any(t not in postings for t in terms) or
                not ((family == "term" and len(terms) == 1) or (family == "and" and len(terms) >= 2))):
            raise ValueError(f"invalid family/terms for {qid}")
        known.add(qid)
        ids = answers.get(qid)
        if (not isinstance(ids, list) or any(type(i) is not int or not 0 <= i <= previous for i in ids)
                or any(a >= b for a, b in zip(ids, ids[1:]))):
            raise ValueError(f"expected sorted distinct answer IDs for {qid}")
    if known != set(answers):
        raise ValueError("query and answer IDs differ")
    return postings, previous + 1, count, queries, answers


def build(out, postings, universe):
    paths, sizes = {}, {}
    with (out / "files.csv").open("w", encoding="utf-8", newline="") as manifest:
        writer = csv.writer(manifest)
        writer.writerow(["term_position", "term", "codec", "relative_path", "df", "file_bytes",
                         "payload_bytes", "directory_header_bytes", "sha256"])
        for codec in FORMATS:
            folder = out / "indexes" / codec
            folder.mkdir(parents=True)
            for pos, (term, ids) in enumerate(postings.items()):
                data = encode(ids, universe, WIDTH, codec)
                idx = Index(data)
                path = folder / f"{pos:06d}.pr01"
                with path.open("xb") as fp:
                    fp.write(data)
                    fp.flush()
                    os.fsync(fp.fileno())
                paths[codec, term] = path
                sizes[codec, term] = (len(data), idx.base)
                writer.writerow([pos, term, codec, path.relative_to(out), len(ids), len(data),
                                 idx.payload_size, idx.base, hashlib.sha256(data).hexdigest()])
    return paths, sizes


class Residency:
    """Inspect an untouched read-only shared file mapping using Linux mincore(2)."""
    def __init__(self):
        if sys.platform != "linux" or not hasattr(os, "POSIX_FADV_DONTNEED"):
            raise ValueError("Linux with posix_fadvise and mincore is required")
        self.lib = ct.CDLL(None, use_errno=True)
        self.lib.mmap.argtypes = (ct.c_void_p, ct.c_size_t, ct.c_int, ct.c_int, ct.c_int, ct.c_long)
        self.lib.mmap.restype = ct.c_void_p
        self.lib.mincore.argtypes = (ct.c_void_p, ct.c_size_t, ct.POINTER(ct.c_ubyte))
        self.lib.mincore.restype = ct.c_int
        self.lib.munmap.argtypes = (ct.c_void_p, ct.c_size_t)
        self.lib.munmap.restype = ct.c_int

    @staticmethod
    def check(failed, operation):
        if failed:
            error = ct.get_errno()
            raise OSError(error, f"{operation}: {os.strerror(error)}")

    def pages(self, fd, length):
        address = self.lib.mmap(None, length, mmap.PROT_READ, mmap.MAP_SHARED, fd, 0)
        self.check(address == ct.c_void_p(-1).value, "mmap")
        try:
            n = (length + PAGE_SIZE - 1) // PAGE_SIZE
            vector = (ct.c_ubyte * n)()
            self.check(self.lib.mincore(address, length, vector) != 0, "mincore")
            return sum(x & 1 for x in vector), n
        finally:
            self.check(self.lib.munmap(address, length) != 0, "munmap")

    def prepare(self, paths, state):
        resident, pages, errors = [], [], []
        advice_calls = 0
        # One descriptor per logical file even if a query repeats a term.
        with ExitStack() as stack:
            handles = [stack.enter_context(p.open("rb", buffering=0)) for p in dict.fromkeys(paths)]
            for fp in handles:
                fd = fp.fileno()
                try:
                    if state == "cold":
                        advice_calls += 1
                        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                    else:
                        for offset in range(0, os.fstat(fd).st_size, PAGE_SIZE):
                            if not os.pread(fd, 1, offset):
                                raise OSError("empty page during hot preparation")
                except OSError as exc:
                    errors.append(str(exc))
            # All preparation completes before probing any member of an AND.
            for fp in handles:
                size = os.fstat(fp.fileno()).st_size
                try:
                    present, n = self.pages(fp.fileno(), size)
                except OSError as exc:
                    errors.append(str(exc))
                    present, n = None, (size + PAGE_SIZE - 1) // PAGE_SIZE
                resident.append(present)
                pages.append(n)
        complete = not errors and all(r == (n if state == "hot" else 0)
                                      for r, n in zip(resident, pages))
        return complete, resident, pages, advice_calls, " | ".join(errors)


def intersect(left, right):
    joined = []
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = left[i], right[j]
        if a < b:
            i += 1
        elif b < a:
            j += 1
        else:
            joined.append(a)
            i += 1
            j += 1
    return joined


def execute(paths, universe):
    # Every query follows this path. Mappings and fds close before return.
    with ExitStack() as stack:
        answer = None
        logical = 0
        for path in paths:
            fp = stack.enter_context(path.open("rb", buffering=0))
            buf = stack.enter_context(mmap.mmap(fp.fileno(), 0, access=mmap.ACCESS_READ))
            idx = Index(buf)
            postings, touched = idx.read(0, universe)
            logical += touched
            answer = postings if answer is None else intersect(answer, postings)
    return answer, logical


def schedules(queries, rounds, seed):
    rng = random.Random(seed)
    n = len(CONDITIONS)
    # Even-size Williams rows balance positions AND ordered first-order carryover in a full block.
    first = [0, 1, 5, 2, 4, 3]
    for r in range(rounds):
        if r % n == 0:
            per_query = []
            for _ in queries:
                labels, shifts = list(CONDITIONS), list(range(n))
                rng.shuffle(labels)
                rng.shuffle(shifts)
                per_query.append((labels, shifts))
        order = list(range(len(queries)))
        rng.shuffle(order)
        for position, q in enumerate(order, 1):
            labels, shifts = per_query[q]
            shift = shifts[r % n]
            yield r + 1, position, queries[q], [labels[(x + shift) % n] for x in first]


def environment(out, args, files):
    try:
        mount = subprocess.check_output(["findmnt", "-n", "-T", str(out), "-o", "FSTYPE,TARGET"],
                                        text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError):
        mount = "unavailable"
    cpu = next((line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")), platform.machine())
    cgroup = {}
    for name in ("cpu.max", "memory.max"):
        path = Path("/sys/fs/cgroup") / name
        try:
            cgroup[name] = path.read_text().strip()
        except OSError:
            cgroup[name] = "unavailable"
    return {"python": sys.version, "unicode_version": unicodedata.unidata_version, "cgroup": cgroup,
            "kernel": platform.release(), "architecture": platform.machine(),
            "cpu_model": cpu, "allowed_cpus": sorted(os.sched_getaffinity(0)), "filesystem_mount": mount,
            "logical_cpus": os.cpu_count(), "page_bytes": PAGE_SIZE, "width_docids": WIDTH,
            "clock": vars(time.get_clock_info("perf_counter")), "rounds": args.rounds, "seed": args.seed,
            "codecs": list(FORMATS), "input_sha256": {p.name: hash_file(p) for p in files},
            "implementation_sha256": {p.name: hash_file(p) for p in (Path(__file__), PROJECT / "posting.py")},
            "timed_boundary": "fresh opens, read-only mmap, PR01 index and directory validation, full "
                              "list decode, ordered AND, result list materialization, close maps/files",
            "page_state": "files fsynced at creation; cold = DONTNEED for full files, then mincore all "
                          "nonresident; hot = pread one byte per page, then mincore all resident; cache "
                          "prep closes before timing. Directory metadata and device caches are uncontrolled.",
            "outside_timing": "frozen query/term-to-file resolution, cache preparation/verification, "
                              "fault snapshots, exact answer checking and CSV serialization",
            "logical_bytes": "decoder payload touches exclude PR01 header and offset table; "
                             "file_bytes counts complete serialized lengths per operand, not disk I/O",
            "balance": "6x6 Williams rows per query per block; final partial block has per-slot "
                       "imbalance at most one. Both row/label assignments and query order are seeded."}


def benchmark(args):
    residency = Residency()
    postings, universe, n_docs, queries, answers = read_inputs(args.inputs, args.answers)
    args.out.mkdir(parents=True, exist_ok=False)
    files = [args.inputs / n for n in ("docs.jsonl", "vocabulary.json", "queries.json")] + [args.answers]
    env = environment(args.out, args, files)
    env.update(documents=n_docs, universe=universe, vocabulary_size=len(postings), queries=len(queries))
    write_json(args.out / "environment.json", env)
    paths, sizes = build(args.out, postings, universe)
    del postings
    totals, verified = Counter(), Counter()
    with (args.out / "observations.csv").open("w", encoding="utf-8", newline="") as raw:
        writer = csv.DictWriter(raw, fieldnames=COLUMNS)
        writer.writeheader()
        for r, qpos, q, conditions in schedules(queries, args.rounds, args.seed):
            for cpos, (codec, cache) in enumerate(conditions, 1):
                inputs = [paths[codec, t] for t in q["terms"]]
                eligible, resident, pages, advice, error = residency.prepare(inputs, cache)
                before = resource.getrusage(resource.RUSAGE_SELF)
                start = time.perf_counter_ns()
                result, logical = execute(inputs, universe)
                elapsed = time.perf_counter_ns() - start
                after = resource.getrusage(resource.RUSAGE_SELF)
                match = result == answers[q["id"]]
                verified_state = int(eligible)
                key = (codec, cache)
                totals[key] += 1
                verified[key] += verified_state
                writer.writerow(dict(
                    round=r, query_position=qpos, condition_position=cpos, query_id=q["id"],
                    family=q["family"], terms_json=json.dumps(q["terms"], ensure_ascii=False),
                    codec=codec, cache=cache, cache_verified=verified_state,
                    resident_pages=sum(resident) if None not in resident else "",
                    total_pages=sum(pages), resident_per_file_json=json.dumps(resident),
                    pages_per_file_json=json.dumps(pages), advice_calls=advice, cache_error=error,
                    observed_elapsed_ns=elapsed, elapsed_ns=elapsed if eligible else "",
                    minor_faults=after.ru_minflt - before.ru_minflt, major_faults=after.ru_majflt - before.ru_majflt,
                    files=len(inputs), file_bytes=sum(sizes[codec, t][0] for t in q["terms"]),
                    directory_header_bytes=sum(sizes[codec, t][1] for t in q["terms"]),
                    logical_payload_bytes=logical, hits=len(result), exact_ordered_match=int(match)))
                if not match:
                    raise ValueError(f"oracle mismatch at round {r}, {q['id']}, {codec}/{cache}")
                # Release the previous result outside the next observation's timing window.
                del result
    summary = {"observations": sum(totals.values()), "exact_ordered_matches": sum(totals.values()),
               "availability": [{"codec": c, "cache": m, "verified": verified[c, m],
                                 "attempted": totals[c, m], "fraction": verified[c, m] / totals[c, m]}
                                for c, m in CONDITIONS]}
    write_json(args.out / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="directory containing the three frozen inputs")
    parser.add_argument("--answers", type=Path, required=True, help="independent exact query answers (JSON object)")
    parser.add_argument("--out", type=Path, required=True, help="new output directory on the filesystem being measured")
    parser.add_argument("--rounds", type=int, default=15)
    parser.add_argument("--seed", type=int, default=13021313)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("rounds must be positive")
    try:
        benchmark(args)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(2, f"bench: {exc}\n")


if __name__ == "__main__":
    main()
