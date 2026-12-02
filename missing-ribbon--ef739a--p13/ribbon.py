"""Subsequence universality over a caller-supplied ordered alphabet (Python 3.10+)."""
import argparse
import json
from pathlib import Path


def tokens(value):
    if isinstance(value, str):
        return list(value)
    if isinstance(value, list) and all(isinstance(x, str) and x for x in value):
        return value
    raise ValueError("use a string of code points or a JSON array of nonempty strings")


def instance(data):
    if not isinstance(data, dict) or not {"alphabet", "stream"} <= data.keys():
        raise ValueError("input requires alphabet and stream")
    alphabet, stream = tokens(data["alphabet"]), tokens(data["stream"])
    symbols = set(alphabet)
    if not symbols or len(symbols) != len(alphabet):
        raise ValueError("alphabet must be nonempty and contain unique symbols")
    if any(token not in symbols for token in stream):
        raise ValueError("stream contains a token outside the alphabet")
    return alphabet, stream


def analyze(data):
    alphabet, stream = instance(data)
    seen, ends, word = set(), [], []
    for i, token in enumerate(stream):
        seen.add(token)
        if len(seen) == len(alphabet):
            ends.append(i + 1)
            word.append(token)
            seen.clear()
    word.append(next(token for token in alphabet if token not in seen))
    return {"schema": "missing-ribbon/1", "length": len(stream), "index": len(ends),
            "ends": ends, "absent": word, "greedy_positions": [e-1 for e in ends] + [None]}


def verify(data, certificate):
    """Verify lower and upper bounds without invoking the certificate constructor."""
    alphabet, stream = instance(data)
    if not isinstance(certificate, dict) or certificate.get("schema") != "missing-ribbon/1":
        raise ValueError("unsupported certificate")
    ends = certificate.get("ends")
    k = certificate.get("index")
    if not isinstance(ends, list) or type(k) is not int or k != len(ends):
        raise ValueError("index must equal number of complete segments")
    n = certificate.get("length")
    if type(n) is not int or n != len(stream):
        raise ValueError("wrong input length")
    domain = set(alphabet)
    start = 0
    for end in ends:
        if type(end) is not int or not start < end <= n:
            raise ValueError("invalid segment end")
        # Every length-k request can choose one position from each such segment.
        section = stream[start:end]
        if set(section) != domain or section[-1] in section[:-1]:
            raise ValueError("segment is incomplete or ends too late")
        start = end
    if set(stream[start:]) == domain:
        raise ValueError("tail contains another complete segment")
    word = certificate.get("absent")
    if not isinstance(word, list) or len(word) != k+1 or any(
            not isinstance(t, str) or t not in domain for t in word):
        raise ValueError("invalid witness alphabet or length")
    trace = certificate.get("greedy_positions")
    if not isinstance(trace, list) or len(trace) != len(word) or trace[-1] is not None:
        raise ValueError("expected one trace position per witness token, ending in null")
    if any(type(p) is not int for p in trace[:-1]):
        raise ValueError("prefix positions must be integers")
    # Earliest matching is complete for subsequence membership by induction.
    pos = 0
    for token, reported in zip(word, trace):
        while pos < n and stream[pos] != token:
            pos += 1
        actual = pos if pos < n else None
        if actual != reported:
            raise ValueError("trace disagrees with earliest possible match")
        if actual is not None:
            pos += 1


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("analyze", "verify"):
        cmd = commands.add_parser(action)
        cmd.add_argument("input", type=Path, help="UTF-8 JSON with alphabet and stream")
        if action == "verify":
            cmd.add_argument("certificate", type=Path)
    args = parser.parse_args()
    try:
        data = read(args.input)
        if args.command == "verify":
            cert = read(args.certificate)
            verify(data, cert)
            result = {"verified": True, "index": cert["index"]}
        else:
            result = analyze(data)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    main()
