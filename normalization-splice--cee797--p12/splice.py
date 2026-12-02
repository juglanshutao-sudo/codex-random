"""Command-line interface for the Unicode 17 cross-chunk NFC inspector."""
import argparse
import codecs
import json
import sys
from contextlib import nullcontext
from pathlib import Path

from nfc import VERSION, StreamNFC, label, normalize


def scalar_chunk(item):
    if isinstance(item, str):
        return item
    if isinstance(item, list):
        for cp in item:
            if type(cp) is not int or not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
                raise ValueError(f"invalid scalar value {cp!r}")
        return "".join(map(chr, item))
    raise ValueError("each chunk must be a string or an array of integer scalar values")


def event_sources(event):
    if event["kind"] == "reorder":
        return {offset for unit in event["before"] for offset in unit["source"]}
    if event["kind"] == "compose":
        return set(event["result"]["source"])
    return set()


def inspect(chunks):
    stream = StreamNFC(trace=True)
    steps = []
    positions = []
    safe = ""
    naive_parts = []
    for i, chunk in enumerate(chunks):
        delta = stream.feed(chunk)
        naive_parts.append(normalize(chunk))
        positions.extend((i, j) for j in range(len(chunk)))
        safe += delta
        steps.append(dict(chunk=i, input=chunk, emitted=delta, safe_prefix=safe,
                          pending=stream.pending_text(), pending_count=stream.pending_count,
                          naive_piece=naive_parts[-1]))
    final_delta = stream.finish()
    output = safe + final_delta
    naive = "".join(naive_parts)
    first = None
    if output != naive:
        limit = min(len(output), len(naive))
        first_index = next((i for i in range(limit) if output[i] != naive[i]), limit)
        unit = stream.output_units[first_index] if first_index < len(output) else None
        sources = set(unit.source) if unit else set()
        events = []
        for index, event in enumerate(stream.events):
            affected = event_sources(event)
            if sources & affected and len({positions[j][0] for j in affected}) > 1:
                events.append(index)
        first = dict(index=first_index, streamed=label(unit.cp) if unit else None,
                     naive=label(ord(naive[first_index])) if first_index < len(naive) else None,
                     input_positions=[dict(offset=j, chunk=positions[j][0], in_chunk=positions[j][1])
                                      for j in sorted(sources)],
                     cross_chunk_events=events)
    return dict(ucd=VERSION, steps=steps, flush=final_delta, nfc=output,
                nfc_codepoints=[label(ord(ch)) for ch in output], naive=naive,
                first_difference=first, peak_pending=stream.peak_pending, events=stream.events)


def line_chunks(handle):
    for line in handle:
        if line.endswith(b"\n"):
            line = line[:-1]
            if line.endswith(b"\r"):
                line = line[:-1]
        yield line.decode("utf8", "strict")


def utf8_normalize(source, sink, read_size):
    normalizer = StreamNFC()
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    while data := source.read(read_size):
        sink.write(normalizer.feed(decoder.decode(data)).encode("utf8"))
    tail = normalizer.feed(decoder.decode(b"", final=True)) + normalizer.finish()
    sink.write(tail.encode("utf8"))


def main():
    parser = argparse.ArgumentParser(description="跨块合字 · Unicode 17 streaming NFC")
    commands = parser.add_subparsers(required=True, dest="command")
    diagnostic = commands.add_parser("inspect", help="show seam analysis as JSON")
    diagnostic.add_argument("file", nargs="?", help="UTF-8 JSON chunk array (default stdin)")
    diagnostic.add_argument("--lines", action="store_true", help="one UTF-8 chunk per LF or CRLF line")
    raw = commands.add_parser("normalize", help="stream UTF-8 NFC bytes to stdout")
    raw.add_argument("file", nargs="?", help="raw UTF-8 file (default stdin)")
    raw.add_argument("--read-size", type=int, default=65536, help="input bytes per read")
    args = parser.parse_args()
    opening = Path(args.file).open("rb") if args.file else nullcontext(sys.stdin.buffer)
    with opening as source:
        if args.command == "normalize":
            if args.read_size <= 0:
                raise ValueError("--read-size must be positive")
            utf8_normalize(source, sys.stdout.buffer, args.read_size)
        else:
            if args.lines:
                chunks = line_chunks(source)
            else:
                raw_chunks = json.loads(source.read().decode("utf8"))
                if not isinstance(raw_chunks, list):
                    raise ValueError("expected a JSON array of chunks")
                chunks = map(scalar_chunk, raw_chunks)
            payload = json.dumps(inspect(chunks), ensure_ascii=False, indent=2)
            sys.stdout.buffer.write((payload + "\n").encode("utf8"))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"splice: {error}", file=sys.stderr)
        sys.exit(2)
