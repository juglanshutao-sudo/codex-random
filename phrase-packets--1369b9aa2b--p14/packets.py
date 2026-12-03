"""Finite Tunstall phrase coding with a shared ordered source model."""
import argparse
import heapq
import hashlib
import json
import os
import stat
import tempfile
import sys
from fractions import Fraction
from math import gcd
from pathlib import Path


BOUND_VERSION = 0xB1
TAG_BYTES = 8
BOUND_PREFIX_BYTES = 1 + TAG_BYTES


class PacketError(ValueError):
    pass


class Codebook:
    def __init__(self, model):
        if not isinstance(model, dict):
            raise PacketError("model must be a JSON object")
        width = model.get("bits")
        if type(width) is not int or not 1 <= width <= 6:
            raise PacketError("bits must be an integer from 1 to 6")
        entries = model.get("alphabet")
        if not isinstance(entries, list) or not 2 <= len(entries) <= 2 ** width:
            raise PacketError("alphabet must contain 2 to 2**bits ordered symbol/weight pairs")
        self.symbols = []
        weights = []
        for entry in entries:
            if not isinstance(entry, list) or len(entry) != 2:
                raise PacketError("expected [symbol, weight] in alphabet")
            symbol, weight = entry
            if not isinstance(symbol, str) or not symbol or symbol in self.symbols:
                raise PacketError("symbols must be distinct nonempty strings")
            if type(weight) is not int or not 1 <= weight <= 65535:
                raise PacketError("weights must be integers from 1 to 65535")
            self.symbols.append(symbol)
            weights.append(weight)
        self.width = width
        self.ranks = {s: i for i, s in enumerate(self.symbols)}
        divisor = gcd(*weights)
        self.relative_weights = [weight // divisor for weight in weights]
        total = sum(weights)
        marginal = [Fraction(w, total) for w in weights]
        heap = [(-Fraction(1), ())]
        self.splits = []
        while len(heap) + len(entries) - 1 <= 2 ** width:
            negative_mass, word = heapq.heappop(heap)
            for rank, p in enumerate(marginal):
                heapq.heappush(heap, (negative_mass * p, word + (rank,)))
            self.splits.append({"prefix": self.names(word), "probability": str(-negative_mass),
                                "leaves_after": len(heap)})
        ordered = sorted((word, -negative_mass) for negative_mass, word in heap)
        self.words = [word for word, _ in ordered]
        self.ids = {word: code for code, word in enumerate(self.words)}
        self.probabilities = [p for _, p in ordered]
        self.mean = sum(len(word) * p for word, p in ordered)

    def model_tag(self):
        """Hash a length-delimited, versioned description of the shared model."""
        digest = hashlib.sha256(b"PhrasePackets/model/1\0")
        digest.update(bytes([self.width, len(self.symbols)]))
        for symbol, weight in zip(self.symbols, self.relative_weights):
            try:
                token = symbol.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise PacketError("bound models require Unicode scalar values in symbols") from exc
            digest.update(len(token).to_bytes(4, "big"))
            digest.update(token)
            digest.update(weight.to_bytes(2, "big"))
        return digest.digest()[:TAG_BYTES]

    def names(self, word):
        return [self.symbols[rank] for rank in word]

    def code(self, word):
        return format(self.ids[word], f"0{self.width}b")

    def describe(self):
        return {"symbols": self.symbols, "width_bits": self.width,
                "reserved_ids": list(range(len(self.words), 2 ** self.width)),
                "splits": self.splits,
                "dictionary": [{"id": i, "bits": self.code(w), "phrase": self.names(w),
                                "probability": str(self.probabilities[i])}
                               for i, w in enumerate(self.words)],
                "expected_phrase_length": str(self.mean),
                "iid_payload_bits_per_symbol": str(self.width / self.mean)}


def encode(book, source, *, bound=False):
    if not isinstance(source, list) or len(source) > 0xffffffff:
        raise PacketError("source must be a JSON array with at most 2**32-1 symbols")
    data = bytearray()
    if bound:
        data.append(BOUND_VERSION)
        data.extend(book.model_tag())
    data.extend(len(source).to_bytes(4, "big"))
    word = ()
    buffer = 0
    size = 0
    for index, symbol in enumerate(source):
        if not isinstance(symbol, str) or symbol not in book.ranks:
            raise PacketError(f"unknown symbol at source index {index}: {symbol!r}")
        word += (book.ranks[symbol],)
        if index == len(source) - 1:
            while word not in book.ids:
                word += (0,)
        if word in book.ids:
            buffer = (buffer << book.width) | book.ids[word]
            size += book.width
            if size >= 8:
                size -= 8
                data.append(buffer >> size)
                buffer &= (1 << size) - 1
            word = ()
    if size:
        data.append(buffer << (8 - size))
    return bytes(data)


def decode(book, data, trace=False, *, bound=False):
    offset = 0
    if bound:
        if not data:
            raise PacketError("truncated bound format marker")
        if data[0] != BOUND_VERSION:
            raise PacketError(f"unsupported bound format marker 0x{data[0]:02x}; expected 0xb1")
        if len(data) < BOUND_PREFIX_BYTES:
            raise PacketError("truncated 64-bit model tag")
        received = data[1:BOUND_PREFIX_BYTES]
        expected = book.model_tag()
        if received != expected:
            raise PacketError(f"model tag mismatch: frame {received.hex()}, local {expected.hex()}")
        offset = BOUND_PREFIX_BYTES
    if len(data) < offset + 4:
        raise PacketError(f"truncated 32-bit symbol count at frame bit {offset * 8}")
    n = int.from_bytes(data[offset:offset + 4], "big")
    pos = (offset + 4) * 8
    source = []
    rows = []
    while len(source) < n:
        start = pos
        if pos + book.width > len(data) * 8:
            raise PacketError(f"truncated phrase ID at frame bit {pos}")
        code = 0
        for _ in range(book.width):
            code = (code << 1) | ((data[pos // 8] >> (7 - pos % 8)) & 1)
            pos += 1
        if code >= len(book.words):
            raise PacketError(f"reserved phrase ID {code} at frame bit {start}")
        word = book.words[code]
        take = min(len(word), n - len(source))
        if any(rank != 0 for rank in word[take:]):
            raise PacketError(f"noncanonical final phrase at frame bit {start}")
        begin = len(source)
        source.extend(book.names(word[:take]))
        if trace:
            rows.append({"frame_bits": [start, pos], "source_span": [begin, len(source)],
                         "id": code, "bits": book.code(word), "source": book.names(word[:take]),
                         "tail_fill": book.names(word[take:])})
    if len(data) != (pos + 7) // 8:
        raise PacketError(f"extra payload bytes after frame bit {pos}")
    if pos % 8 and data[-1] & ((1 << (-pos % 8)) - 1):
        raise PacketError(f"nonzero alignment bits after frame bit {pos}")
    return source, rows


def cost(n, payload, bound=False):
    align = -payload % 8
    metadata = {"format_bits": 8, "model_tag_bits": 8 * TAG_BYTES} if bound else {}
    total = 32 + payload + align + sum(metadata.values())
    return {"source_symbols": n, "header_bits": 32, **metadata, "payload_bits": payload,
            "alignment_bits": align, "frame_bits": total, "frame_bytes": total // 8,
            "frame_bits_per_symbol": str(Fraction(total, n)) if n else None}


def replay(book, data, *, bound=False):
    source, rows = decode(book, data, trace=True, bound=bound)
    identity = {"format": "bound-v1", "verified_model_tag": data[1:BOUND_PREFIX_BYTES].hex()} if bound else {}
    symbol_width = (len(book.symbols) - 1).bit_length()
    return {**identity, "frame_hex": data.hex(" "), "iid_payload_bits_per_symbol": str(book.width / book.mean),
            "tunstall": cost(len(source), book.width * len(rows), bound),
            "fixed_symbol_baseline": cost(len(source), symbol_width * len(source), bound),
            "baseline_symbol_width": symbol_width, "phrases": rows}


def write_frame(output, packet, inputs):
    """Publish a fully written frame in one rename, after protecting source aliases."""
    try:
        target = Path(output).resolve()
    except RuntimeError as exc:
        raise PacketError(f"cannot resolve output path {output}: {exc}") from exc
    try:
        current = target.stat()
    except FileNotFoundError:
        current = None
    if current is not None:
        for source in inputs:
            if os.path.samestat(current, Path(source).stat()):
                raise PacketError(f"output {output} aliases input {source}")
        if not stat.S_ISREG(current.st_mode):
            raise PacketError(f"output is not a regular file: {output}")
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".phrase-packet-",
                                         delete=False) as stream:
            temp_path = Path(stream.name)
            stream.write(packet)
            stream.flush()
            if current is not None:
                os.chmod(temp_path, current.st_mode & 0o777)
            os.fsync(stream.fileno())
        os.replace(temp_path, target)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for op, help_text in (("book", "show dictionary, splits and exact IID rate"),
                          ("encode", "write one binary frame"),
                          ("decode", "recover source tokens from a frame"),
                          ("replay", "inspect phrase intervals and measured costs")):
        command = sub.add_parser(op, help=help_text)
        command.add_argument("--bound", action="store_true",
                             help="use bound-v1 framing with a verified 64-bit shared-model tag")
        command.add_argument("model", help="JSON model with ordered alphabet and bits")
        if op == "encode":
            command.add_argument("message", help="JSON array of token strings")
            command.add_argument("output", help="binary output path")
        elif op != "book":
            command.add_argument("frame", help="binary frame path")
    args = parser.parse_args()
    try:
        book = Codebook(read_json(args.model))
        if args.operation == "book":
            result = book.describe()
            if args.bound:
                result["model_tag"] = book.model_tag().hex()
        elif args.operation == "encode":
            packet = encode(book, read_json(args.message), bound=args.bound)
            write_frame(args.output, packet, (args.model, args.message))
            result = {"frame_bytes": len(packet), "output": args.output}
        else:
            data = Path(args.frame).read_bytes()
            if args.operation == "decode":
                result, _ = decode(book, data, bound=args.bound)
            else:
                result = replay(book, data, bound=args.bound)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        print(f"phrase-packets: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(cli())
