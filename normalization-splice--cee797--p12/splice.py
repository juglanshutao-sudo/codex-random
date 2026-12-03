"""Command-line interface for the Unicode 17 cross-chunk NFC inspector."""
import argparse
import codecs
import json
import sys
from contextlib import nullcontext
from pathlib import Path

from spill import SpillNFCWriter
from nfc import VERSION, StreamNFC, label, normalize, tables


def scalar_chunk(item):
    if isinstance(item, str):
        return item
    if isinstance(item, list):
        for cp in item:
            if type(cp) is not int or not 0 <= cp <= 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
                raise ValueError(f"invalid scalar value {cp!r}")
        return "".join(map(chr, item))
    raise ValueError("each chunk must be a string or an array of integer scalar values")


def location(offset, positions):
    chunk, in_chunk = positions[offset]
    return dict(offset=offset, chunk=chunk, in_chunk=in_chunk)


def cross_chunk_witness(event, sources, positions):
    """Return one concrete source pair for this output, without listing all inversions."""
    if event["kind"] == "compose":
        if not sources.intersection(event["result"]["source"]):
            return None
        for left in event["left"]["source"]:
            for right in event["right"]["source"]:
                if positions[left][0] != positions[right][0]:
                    return dict(kind="compose", left=location(left, positions),
                                right=location(right, positions))
        return None
    if event["kind"] != "reorder":
        return None
    # In a stable CCC sort, strictly descending original pairs alone are reversed.
    # A decomposed mark has one source, even when its original scalar expands twice.
    before = event["before"]
    classes = [tables().ccc[int(unit["cp"][2:], 16)] for unit in before]
    for i, focus in enumerate(before):
        offset = focus["source"][0]
        if offset not in sources:
            continue
        for j, other in enumerate(before):
            if positions[other["source"][0]][0] == positions[offset][0]:
                continue
            left, right = sorted((i, j))
            if classes[left] > classes[right]:
                return dict(kind="reorder", before_indexes=[left, right],
                            ccc=[classes[left], classes[right]],
                            left=location(before[left]["source"][0], positions),
                            right=location(before[right]["source"][0], positions))
    return None


def naive_origin(index, steps, positions):
    # Re-run only the baseline chunk owning this output, mapping its local origins
    # back to the same global coordinates used by the streaming engine.
    out_start = input_start = 0
    for step in steps:
        next_out = out_start + len(step["naive_piece"])
        if index < next_out:
            traced = StreamNFC(trace=True)
            traced.feed(step["input"])
            traced.finish()
            local = traced.output_units[index - out_start].source
            return [location(input_start + j, positions) for j in sorted(local)]
        out_start = next_out
        input_start += len(step["input"])
    return []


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
        witnesses = []
        for index, event in enumerate(stream.events):
            witness = cross_chunk_witness(event, sources, positions)
            if witness is not None:
                witnesses.append(dict(event=index, **witness))
        first = dict(index=first_index, streamed=label(unit.cp) if unit else None,
                     naive=label(ord(naive[first_index])) if first_index < len(naive) else None,
                     input_positions=[location(j, positions) for j in sorted(sources)],
                     naive_input_positions=naive_origin(first_index, steps, positions),
                     cross_chunk_events=[w["event"] for w in witnesses], witnesses=witnesses)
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


def utf8_normalize(source, sink, read_size, spill_after=None):
    if not 1 <= read_size <= sys.maxsize:
        raise ValueError(f"--read-size must be between 1 and {sys.maxsize}")
    # This parameter is an upper bound. Avoid asking a pipe to allocate an enormous
    # buffer before the first byte arrives, including for representable huge values.
    read_size = min(read_size, 1024 * 1024)
    decoder = codecs.getincrementaldecoder("utf-8")("strict")

    def decoded():
        while data := source.read(read_size):
            yield decoder.decode(data)
        yield decoder.decode(b"", final=True)

    if spill_after is not None:
        with SpillNFCWriter(sink, spill_after) as writer:
            for chunk in decoded():
                writer.feed(chunk)
            writer.finish()
    else:
        normalizer = StreamNFC()
        for chunk in decoded():
            sink.write(normalizer.feed(chunk).encode("utf8"))
        sink.write(normalizer.finish().encode("utf8"))


def main():
    parser = argparse.ArgumentParser(description="跨块合字 · Unicode 17 streaming NFC")
    commands = parser.add_subparsers(required=True, dest="command")
    diagnostic = commands.add_parser("inspect", help="show seam analysis as JSON")
    diagnostic.add_argument("file", nargs="?", help="UTF-8 JSON chunk array (default stdin)")
    diagnostic.add_argument("--lines", action="store_true", help="one UTF-8 chunk per LF or CRLF line")
    raw = commands.add_parser("normalize", help="stream UTF-8 NFC bytes to stdout")
    raw.add_argument("file", nargs="?", help="raw UTF-8 file (default stdin)")
    raw.add_argument("--read-size", type=int, default=65536, help="maximum input bytes per read (internal reads up to 1 MiB)")
    raw.add_argument("--spill-after", type=int, metavar="MARKS",
                     help="spill a segment to temporary files when this mark count is exceeded")
    args = parser.parse_args()
    opening = Path(args.file).open("rb") if args.file else nullcontext(sys.stdin.buffer)
    with opening as source:
        if args.command == "normalize":
            utf8_normalize(source, sys.stdout.buffer, args.read_size, args.spill_after)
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
