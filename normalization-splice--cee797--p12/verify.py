"""Fail-fast reproducible conformance suite. No host Unicode normalization is used."""
import gzip
import hashlib
import itertools
import io
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from nfc import DATA, VERSION, StreamNFC, normalize, tables
from splice import inspect
from spill import SpillNFCWriter

HERE = Path(__file__).resolve().parent
HASHES = {
    "NormalizationTest": "5019ffd530751a741900c849c0e010332f142a3612234639bd200b82138a87db",
    "DerivedNormalizationProps": "71fd6a206a2c0cdd41feb6b7f656aa31091db45e9cedc926985d718397f9e488",
    "UnicodeData": "2e1efc1dcb59c575eedf5ccae60f95229f706ee6d031835247d843c11d96470c",
}


def require(value, context):
    if not value:
        raise AssertionError(context)


DISK = Counter()


def disk_case(chunks, expected, context, limit=0):
    sink = io.BytesIO()
    with SpillNFCWriter(sink, limit) as writer:
        for chunk in chunks:
            writer.feed(chunk)
            require(expected.startswith(sink.getvalue().decode()), ("disk unsafe prefix", context))
        writer.finish()
        require(sink.getvalue().decode() == expected, ("disk NFC", context))
        DISK["cases"] += 1
        DISK["spilled_segments"] += writer.runs.spills


def stream_case(chunks, expected, context):
    stream = StreamNFC()
    prefix = ""
    for chunk in chunks:
        prefix += stream.feed(chunk)
        require(expected.startswith(prefix), (context, "unsafe prefix", chunks, prefix, expected))
    result = prefix + stream.finish()
    require(result == expected, (context, chunks, result, expected))
    disk_case(chunks, expected, context)


def official():
    part = None
    part1 = set()
    per_part = Counter()
    single_cuts = batch_equalities = 0
    with gzip.open(DATA / "NormalizationTest.txt.gz", "rt", encoding="utf8") as f:
        for number, raw in enumerate(f, 1):
            line = raw.partition("#")[0].strip()
            if line.startswith("@"):
                part = line
                continue
            if not line:
                continue
            columns = ["".join(chr(int(cp, 16)) for cp in field.split())
                       for field in line.split(";")[:5]]
            per_part[part] += 1
            if part == "@Part1":
                part1.add(ord(columns[0]))
            for col, text in enumerate(columns):
                expected = columns[1 if col < 3 else 3]
                require(normalize(text) == expected, (number, col, "batch"))
                disk_case([text], expected, (number, col, "one chunk"))
                batch_equalities += 1
                for cut in range(len(text) + 1):
                    stream_case((text[:cut], text[cut:]), expected, (number, col + 1, cut))
                    single_cuts += 1
    assigned = set()
    first = None
    with gzip.open(DATA / "UnicodeData.txt.gz", "rt", encoding="utf8") as f:
        for raw in f:
            fields = raw.split(";")
            cp = int(fields[0], 16)
            if fields[1].endswith(", First>"):
                first = cp
            elif fields[1].endswith(", Last>"):
                assigned.update(range(first, cp + 1))
                first = None
            else:
                assigned.add(cp)
    identity = Counter()
    for cp in range(0x110000):
        if cp in part1 or 0xD800 <= cp <= 0xDFFF:
            continue
        text = chr(cp)
        require(normalize(text) == text, ("part1 complement", hex(cp)))
        disk_case([text], text, ("singleton", cp))
        identity["assigned" if cp in assigned else "other_scalar"] += 1
    return dict(row_count=sum(per_part.values()), parts=per_part, batch_equalities=batch_equalities,
                single_cuts=single_cuts, part1_sources=len(part1), singleton_identity=identity)


def batch_oracle(text):
    # Independent batch state machine against which to check synthetic partitions.
    db = tables()
    decomposed = []

    def expand(cp):
        children = db.mapping(cp)
        if children:
            for child in children:
                expand(child)
        else:
            decomposed.append(cp)

    for char in text:
        expand(ord(char))
    ordered = []
    for cp in decomposed:
        ccc = db.ccc.get(cp, 0)
        index = len(ordered)
        if ccc:
            while index > 0 and db.ccc.get(ordered[index - 1], 0) > ccc:
                index -= 1
        ordered.insert(index, cp)
    output = []
    head = None
    last = 0
    for cp in ordered:
        ccc = db.ccc.get(cp, 0)
        joint = None if head is None else db.pair(output[head], cp)
        if joint is not None and (last == 0 or last < ccc):
            output[head] = joint
        else:
            if ccc == 0:
                head = len(output)
            last = ccc
            output.append(cp)
    return "".join(map(chr, output))


def exhaustive():
    alphabet = "A\u0301\u0323\u0305\u0344각ো"
    runs = sequences = 0
    for length in range(5):
        for chars in itertools.product(alphabet, repeat=length):
            text = "".join(chars)
            expected = batch_oracle(text)
            sequences += 1
            for mask in range(1 << max(0, length - 1)):
                seams = [0, *(j for j in range(1, length) if mask & (1 << (j-1))), length]
                chunks = [text[a:b] for a, b in zip(seams, seams[1:])]
                stream_case(["", *chunks, ""], expected, (text, mask))
                runs += 1
    return dict(alphabet=[f"U+{ord(ch):04X}" for ch in alphabet], lengths=[0, 4],
                sequences=sequences, partitions=runs)


def boundaries():
    checks = []
    for name, chunks, target, event in [
        ("hangul", ["ᄀ", "ᅡ", "ᆨ"], "각", "compose"),
        ("bengali", ["ে", "া"], "ো", "compose"),
        ("equal_class_blocks", ["A\u0305", "\u0301"], "A\u0305\u0301", "blocked"),
        ("blocked_zero", ["ᄀ\u0301", "ᅡ"], "ᄀ\u0301ᅡ", "blocked"),
        ("leading_reorder", ["\u0301", "\u0323"], "\u0323\u0301", "reorder"),
        ("composition_exclusion", ["\u0344"], "\u0308\u0301", "decompose"),
        ("recursive", ["\u212B", "\u0301"], "Ǻ", "decompose"),
        ("do_not_compat_fold", ["Ａℌ①"], "Ａℌ①", None),
        ("empty", ["", ""], "", None),
    ]:
        report = inspect(chunks)
        require(report["nfc"] == target, name)
        if event:
            require(event in [e["kind"] for e in report["events"]], name)
        if name == "composition_exclusion":
            require(any(e.get("excluded") for e in report["events"]), name)
        if report["naive"] != target:
            require(report["first_difference"]["cross_chunk_events"], name)
        checks.append(name)

    for name, chunks, expected_events in [
        ("intra_only_reorder", ["A\u0316\u0334", "\u0301"], [1]),
        ("true_cross_reorder", ["\u0301", "\u0323"], [0]),
    ]:
        d = inspect(chunks)
        require(d["first_difference"]["cross_chunk_events"] == expected_events, name)
        checks.append(name)

    size = 80_000
    stream = StreamNFC()
    require(stream.feed("B") == "", "starter")
    for _ in range(size // 2):
        require(stream.feed("\u0305\u0323") == "", "unbounded tail")
    require(stream.pending_count == size + 1, "no premature flushing")
    require(stream.finish() == "Ḅ" + "\u0323" * (size//2 - 1) + "\u0305" * (size//2), "long stable ordering")
    require(stream.finish() == "", "idempotent flush")
    try:
        stream.feed("")
    except ValueError:
        pass
    else:
        raise AssertionError("feed after finish")
    atomic = StreamNFC()
    atomic.feed("A")
    try:
        atomic.feed("X\ud800")
    except ValueError:
        pass
    else:
        raise AssertionError("surrogate")
    require(atomic.feed("\u0301") + atomic.finish() == "Á", "atomic chunk validation")
    return dict(named=checks, long_marks=size, peak_pending=stream.peak_pending,
                lifecycle=["idempotent finish", "closed feed rejection", "atomic invalid scalar"])


def cli():
    def call(args, source):
        return subprocess.run([sys.executable, "-B", str(HERE/"splice.py"), *args], input=source, capture_output=True)

    good = "A\u0301\r\n각𐀀\ufeff"
    for n in range(1, len(good.encode()) + 1):
        result = call(["normalize", "--read-size", str(n)], good.encode())
        require(result.returncode == 0 and result.stdout == ("Á\r\n각𐀀\ufeff").encode(), ("byte cuts", n))
        spilled = call(["normalize", "--spill-after", "0", "--read-size", str(n)], good.encode())
        require(spilled.returncode == 0 and result.stdout == spilled.stdout, ("disk byte cuts", n))
    lines = call(["inspect", "--lines"], "A\r\n\n\u0301\n".encode())
    d = json.loads(lines.stdout)
    require(d["nfc"] == "Á" and [s["input"] for s in d["steps"]] == ["A", "", "\u0301"], "line decoder")
    maximum = call(["normalize", "--read-size", str(sys.maxsize)], good.encode())
    require(maximum.returncode == 0 and maximum.stdout == "Á\r\n각𐀀\ufeff".encode(), "maximum size")
    invalid = [
        (["normalize", "--spill-after", "-1"], b"x"),
        (["normalize", "--read-size", str(1 << 100)], b"A"),
        (["normalize"], b"\xf0\x9f"), (["normalize"], b"\xc0\x80"),
        (["normalize", "--read-size", "0"], b"x"), (["inspect"], b"[true]"),
        (["inspect"], b'["\\ud800"]'), (["inspect"], b"[[1114112]]"), (["inspect"], b"[[true]]"),
        (["inspect"], b"{}"), (["inspect","--lines"], b"\xff"),
    ]
    for args, data in invalid:
        result = call(args, data)
        require(result.returncode == 2 and result.stderr.startswith(b"splice: ") and b"Traceback" not in result.stderr, (args, data))
    example = call(["inspect", str(HERE/"examples/seams.json")], b"")
    require(example.stdout == (HERE/"evidence/demo-v3.json").read_bytes() and example.returncode == 0, "demo reproduction")
    return dict(utf8_read_sizes=len(good.encode()), invalid_cases=len(invalid), lines=True, demo_exact=True)


def main():
    for name, expected in HASHES.items():
        with gzip.open(DATA / f"{name}.txt.gz", "rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == expected, name)
    print(json.dumps(dict(version=VERSION, hashes=HASHES, official=official(), short=exhaustive(),
                          boundary=boundaries(), cli=cli(), disk_backend=DISK), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
