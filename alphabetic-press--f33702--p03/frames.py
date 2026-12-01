"""Text interchange format. The sample frame carries a bit length via its bit string."""
import hashlib
import json

from prefix import METHODS, codes_for, validate_weights, weighted_cost

MAX_TOKENS = 1_000_000


def table_parts(table):
    if not isinstance(table, list) or any(not isinstance(row, list) or len(row) != 2 for row in table):
        raise ValueError('weights must be a JSON array of [symbol, weight] rows')
    symbols = [row[0] for row in table]
    weights = [row[1] for row in table]
    validate_weights(weights)
    if any(not isinstance(s, str) or not s for s in symbols) or len(set(symbols)) != len(symbols):
        raise ValueError("symbols must be distinct nonempty strings")
    return symbols, weights


def book_for(table, method):
    symbols, weights = table_parts(table)
    codes = codes_for(weights, method)
    return {"format": "alphabetic-press/book/1", "method": method,
            "entries": [[s, w, c] for s, w, c in zip(symbols, weights, codes)],
            "total_weight": sum(weights), "weighted_bits": weighted_cost(weights, codes)}


def inspect_book(book):
    if not isinstance(book, dict) or book.get("format") != "alphabetic-press/book/1":
        raise ValueError("unknown codebook format")
    if book.get("method") not in METHODS:
        raise ValueError("unknown codebook method")
    entries = book.get("entries")
    if not isinstance(entries, list) or any(not isinstance(row, list) or len(row) != 3 for row in entries):
        raise ValueError("invalid codebook entries")
    symbols, weights = table_parts([row[:2] for row in entries])
    codes = [row[2] for row in entries]
    if any(not isinstance(c, str) or len(c) >= len(entries) or set(c) - {"0", "1"} for c in codes):
        raise ValueError("invalid codeword")
    ordered = sorted(codes)
    if any(b.startswith(a) for a, b in zip(ordered, ordered[1:])):
        raise ValueError("duplicate codeword or prefix collision")
    if book["method"] != "huffman" and ordered != codes:
        raise ValueError("codeword order does not match alphabet order")
    deepest = max(map(len, codes))
    if sum(1 << (deepest - len(c)) for c in codes) != 1 << deepest:
        raise ValueError("codebook does not describe a full binary tree")
    if book.get("total_weight") != sum(weights) or book.get("weighted_bits") != weighted_cost(weights, codes):
        raise ValueError("inconsistent codebook totals")
    if codes != codes_for(weights, book["method"]):
        raise ValueError("codewords disagree with the declared generation method")
    return dict(zip(symbols, codes)), {c: s for s, c in zip(symbols, codes)}


def book_id(book):
    # ASCII escapes provide identical bytes on machines with different default locales.
    data = json.dumps(book, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def encode(book, message):
    forward, _ = inspect_book(book)
    if not isinstance(message, list) or len(message) > MAX_TOKENS:
        raise ValueError(f"message must be an array of at most {MAX_TOKENS} tokens")
    if any(not isinstance(s, str) or s not in forward for s in message):
        raise ValueError("message contains a token absent from the codebook")
    return {"format": "alphabetic-press/frame/1", "book_sha256": book_id(book),
            "count": len(message), "bits": "".join(forward[s] for s in message)}


def decode(book, frame):
    _, inverse = inspect_book(book)
    if not isinstance(frame, dict) or frame.get("format") != "alphabetic-press/frame/1":
        raise ValueError("unknown frame format")
    if frame.get("book_sha256") != book_id(book):
        raise ValueError("frame and codebook fingerprints differ")
    count, bits = frame.get("count"), frame.get("bits")
    if type(count) is not int or not 0 <= count <= MAX_TOKENS or not isinstance(bits, str):
        raise ValueError("invalid frame token count or bits")
    if set(bits) - {"0", "1"}:
        raise ValueError("nonbinary frame")
    if "" in inverse:
        if bits:
            raise ValueError("singleton frame must have zero payload bits")
        return [inverse[""]] * count
    message, prefix = [], ""
    for ch in bits:
        prefix += ch
        if prefix in inverse:
            message.append(inverse[prefix])
            prefix = ""
    if prefix or len(message) != count:
        raise ValueError("incomplete codeword or discrepant token count")
    return message
