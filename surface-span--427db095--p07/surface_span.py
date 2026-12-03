"""Locate CoNLL-U surface tokens in reconstructed sentence text. Python 3.10+."""
import argparse
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass
import json
import re
import sys


WORD = re.compile(r"[1-9][0-9]*\Z")
RANGE = re.compile(r"([1-9][0-9]*)-([1-9][0-9]*)\Z")
EMPTY = re.compile(r"(0|[1-9][0-9]*)\.([1-9][0-9]*)\Z")
META = re.compile(r"^# (sent_id|text) = ?(.*)$")


class InputError(Exception):
    def __init__(self, line, reason):
        self.line, self.reason = line, reason
        super().__init__(reason)


@dataclass
class Token:
    id: str
    form: str
    line: int
    no_space: bool
    members: list
    spacing: list


def blocks(stream):
    """Yield one sentence at a time; keep physical file line numbers."""
    block = []
    for number, raw in enumerate(stream, 1):
        try:
            row = raw.removesuffix(b"\n").removesuffix(b"\r").decode("utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(number, f"invalid UTF-8 at byte {exc.start} of line") from exc
        if row:
            block.append((number, row))
        elif block:
            yield block
            block = []
    if block:
        yield block


def index_value(value, line):
    # A physically realizable file with consecutive IDs has far fewer than 10^18 rows.
    if len(value) > 18:
        raise InputError(line, "ID exceeds supported 18 digits")
    return int(value)


def scan(block, result):
    metadata = {}
    surface, empty, notices = [], [], []
    seen_word = 0
    empty_index = 0
    range_end = 0
    last_range = None
    data_started = False
    for line, row in block:
        if row.startswith("#"):
            if data_started:
                raise InputError(line, "comment after token rows")
            match = META.fullmatch(row)
            if match:
                key, value = match.groups()
                if key in metadata:
                    raise InputError(line, f"duplicate # {key}")
                metadata[key] = value
                if key == "sent_id":
                    if not value.strip():
                        raise InputError(line, "empty sent_id")
                    result[key] = value
                elif key == "text":
                    result["text_line"] = line
            continue
        data_started = True
        fields = row.split("\t")
        if len(fields) != 10 or any(f == "" for f in fields):
            raise InputError(line, "need 10 nonempty tab-separated columns")
        key, form, misc = fields[0], fields[1], fields[9].split("|")
        entry = Token(key, form, line, "SpaceAfter=No" in misc, [], [])
        if WORD.fullmatch(key):
            word = index_value(key, line)
            if word != seen_word + 1:
                raise InputError(line, f"expected integer word {seen_word + 1}, got {key}")
            seen_word = word
            empty_index = 0
            if word <= range_end:
                last_range.members.append({"id": key, "line": line, "form": form})
                continue
        elif match := RANGE.fullmatch(key):
            start, end = (index_value(n, line) for n in match.groups())
            if seen_word < range_end:
                raise InputError(line, f"range {key} overlaps or interrupts {last_range.id} (line {last_range.line})")
            if end <= start or start != seen_word + 1:
                raise InputError(line, f"range {key} must precede its first word and cover at least two words")
            last_range, range_end = entry, end
        elif match := EMPTY.fullmatch(key):
            base, suffix = (index_value(n, line) for n in match.groups())
            if base != seen_word or suffix != empty_index + 1:
                raise InputError(line, f"expected empty node {seen_word}.{empty_index + 1}, got {key}")
            if last_range and not last_range.members:
                raise InputError(line, f"empty node {key} separates range from first word")
            empty_index = suffix
            empty.append({"id": key, "line": line, "form": form})
            continue
        else:
            raise InputError(line, f"invalid token ID {key!r}")

        for attr in misc:
            name = attr.partition("=")[0]
            if name in {"SpacesBefore", "SpacesAfter", "SpacesInToken"}:
                entry.spacing.append(attr)
                notices.append({"line": line, "attribute": attr, "reason": "extended spacing excluded from basic reconstruction"})
            if name == "SpaceAfter" and attr != "SpaceAfter=No":
                raise InputError(line, f"invalid spacing attribute {attr!r}")
        surface.append(entry)
    if seen_word < range_end:
        raise InputError(last_range.line, f"range {last_range.id} extends beyond last word {seen_word}")
    if not seen_word:
        raise InputError(block[0][0], "sentence has no integer word")
    return surface, empty, notices, metadata.get("text")


def first_diff(gold, actual, tokens):
    if gold == actual:
        return None
    pos = next((i for i, (a, b) in enumerate(zip(gold, actual)) if a != b), min(len(gold), len(actual)))
    source = tokens[-1]
    place = "sentence_end"
    for i, t in enumerate(tokens):
        start, end = t["char"]
        if pos < end:
            source, place = t, "form"
            break
        if pos == end and t["after"]:
            source, place = t, "separator_after"
            break
        if pos == end and i + 1 < len(tokens) and gold[pos:pos+1].isspace():
            if gold[pos:].lstrip().startswith(tokens[i+1]["form"]):
                source, place = t, "missing_separator_after"
                break
    return {"char": pos, "byte": len(actual[:pos].encode()), "reference": gold[pos:pos+1] or None,
            "reconstructed": actual[pos:pos+1] or None, "line": source["line"],
            "token_id": source["id"], "location": place,
            "source_column": {"form": "FORM", "sentence_end": None}.get(place, "MISC")}


ESCAPES = {"s": " ", "t": "\t", "r": "\r", "n": "\n", "p": "|", "\\": "\\"}


def decode_spacing(value, line, name):
    decoded = []
    i = 0
    while i < len(value):
        char = value[i]
        if char == "\\":
            escape = value[i+1:i+2]
            if escape not in ESCAPES:
                raise InputError(line, f"{name}: unknown or unfinished escape at value index {i}")
            char = ESCAPES[escape]
            i += 1
        decoded.append(char)
        i += 1
    return "".join(decoded)


def annotated_fragment(surface):
    """Trace every character to a surface row; keep explicit encoded attributes."""
    segments, parts = [], []
    chars = octets = 0

    def append(token, kind, raw, source, encoded=None):
        nonlocal chars, octets
        char_end = chars + len(raw)
        byte_end = octets + len(raw.encode())
        seg = {"kind": kind, "id": token.id, "line": token.line, "source": source,
               "char": [chars, char_end], "byte": [octets, byte_end]}
        if encoded is not None:
            seg["encoded"] = encoded
        segments.append(seg)
        parts.append(raw)
        chars, octets = char_end, byte_end

    for i, token in enumerate(surface):
        attrs = {}
        for attr in token.spacing:
            name, equals, value = attr.partition("=")
            if not equals or name in attrs:
                raise InputError(token.line, f"missing '=' or repeated {name}")
            attrs[name] = value
        if "SpacesBefore" in attrs:
            if i:
                raise InputError(token.line, "SpacesBefore is supported only on the first surface token")
            value = attrs["SpacesBefore"]
            append(token, "before", decode_spacing(value, token.line, "SpacesBefore"), "MISC.SpacesBefore", value)
        if "SpacesInToken" in attrs:
            value = attrs["SpacesInToken"]
            append(token, "token", decode_spacing(value, token.line, "SpacesInToken"), "MISC.SpacesInToken", value)
        else:
            append(token, "token", token.form, "FORM")
        if "SpacesAfter" in attrs:
            if token.no_space:
                raise InputError(token.line, "SpacesAfter conflicts with SpaceAfter=No")
            value = attrs["SpacesAfter"]
            append(token, "after", decode_spacing(value, token.line, "SpacesAfter"), "MISC.SpacesAfter", value)
        elif token.no_space:
            append(token, "after", "", "MISC.SpaceAfter=No")
        elif i + 1 < len(surface):
            append(token, "after", " ", "default_space")
        else:
            append(token, "after", "", "sentence_end")
    return {"text": "".join(parts), "offset_basis": "annotated_sentence_fragment", "segments": segments}


def inspect(block, ordinal, annotated=False):
    result = {"ordinal": ordinal, "sent_id": None, "start_line": block[0][0], "text_line": None}
    try:
        surface, empty, notices, gold = scan(block, result)
        if annotated:
            result["annotated_fragment"] = annotated_fragment(surface)
    except InputError as exc:
        return {**result, "status": "invalid", "error": {"line": exc.line, "reason": exc.reason}}
    chars = octets = 0
    parts, tokens = [], []
    for i, t in enumerate(surface):
        char_end = chars + len(t.form)
        byte_end = octets + len(t.form.encode())
        after = "" if t.no_space or i + 1 == len(surface) else " "
        tokens.append({"id": t.id, "form": t.form, "line": t.line, "char": [chars, char_end],
                       "byte": [octets, byte_end], "after": after, "members": t.members})
        parts.extend((t.form, after))
        chars, octets = char_end + len(after), byte_end + len(after)
    text = "".join(parts)
    diff = first_diff(gold, text, tokens) if gold is not None else None
    status = "unverified" if gold is None else "mismatch" if diff else "match"
    return {**result, "status": status, "text": text, "reference": gold,
            "offset_basis": "reconstructed_sentence", "tokens": tokens,
            "empty_nodes": empty, "first_difference": diff, "notices": notices}


def quoted(value):
    return json.dumps(value, ensure_ascii=False)


def table(result):
    print(f"[{result['ordinal']}] {quoted(result['sent_id'])}  {result['status']}  line {result['start_line']}")
    if result["status"] == "invalid":
        print(f"  line {result['error']['line']}: {result['error']['reason']}")
        return
    print("text ", quoted(result["text"]))
    print("line\tid\tchar [a,b)\tbyte [a,b)\tform\tmember IDs")
    for t in result["tokens"]:
        members = ",".join(m["id"] for m in t["members"]) or "—"
        char = f"[{t['char'][0]},{t['char'][1]})"
        byte = f"[{t['byte'][0]},{t['byte'][1]})"
        print(f"{t['line']}\t{t['id']}\t{char}\t{byte}\t{quoted(t['form'])}\t{members}")
    if result["empty_nodes"]:
        print("empty (no surface span)", quoted(result["empty_nodes"]))
    if result["first_difference"]:
        print(f"# text line {result['text_line']} ", quoted(result["reference"]))
        print("first difference ", quoted(result["first_difference"]))
    if "annotated_fragment" in result:
        fragment = result["annotated_fragment"]
        print("annotated fragment ", quoted(fragment["text"]))
        for span in fragment["segments"]:
            if "encoded" in span:
                print("annotated source ", quoted(span))
    for notice in result["notices"]:
        print("spacing notice ", quoted(notice))
    print()


def run(args, stream):
    counts = Counter()
    seen = {}
    fragment = None
    for ordinal, block in enumerate(blocks(stream), 1):
        r = inspect(block, ordinal, args.annotated or args.format == "fragment")
        sid = r["sent_id"]
        if args.sent_id is not None and args.sent_id != sid:
            continue
        if sid is not None and sid in seen:
            r = {k: r[k] for k in ("ordinal", "sent_id", "start_line", "text_line")}
            r.update(status="invalid", error={"line": r["start_line"], "reason": f"duplicate sent_id, first sentence starts on line {seen[sid]}"})
        elif sid is not None:
            seen[sid] = r["start_line"]
        counts[r["status"]] += 1
        if args.format == "fragment" and "annotated_fragment" in r:
            fragment = r["annotated_fragment"]["text"]
        elif args.format == "jsonl":
            print(quoted(r))
        elif args.format == "table":
            table(r)
        elif args.format == "text":
            if "text" in r:
                print(r["text"])
            else:
                print(quoted(r), file=sys.stderr)
        if args.format in {"summary", "text", "fragment"} and r["status"] in {"mismatch", "unverified"}:
            print(quoted({k:r[k] for k in ("sent_id", "status", "start_line", "first_difference")}), file=sys.stderr)
        if args.format in {"summary", "fragment"} and r["status"] == "invalid":
            print(quoted(r), file=sys.stderr)
    if not counts:
        print("sent_id not found" if args.sent_id is not None else "no sentences found", file=sys.stderr)
        return 2
    if args.format == "summary":
        print(quoted({"sentences": sum(counts.values()), **dict(sorted(counts.items()))}))
    if counts["invalid"]:
        return 2
    if args.format == "fragment":
        sys.stdout.buffer.write(fragment.encode("utf-8"))
    return int(bool(counts["mismatch"] or counts["unverified"]))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", help="CoNLL-U file, or - for UTF-8 stdin")
    p.add_argument("--sent-id", help="select exact sentence ID")
    p.add_argument("--annotated", action="store_true", help="also decode MISC spacing and trace the sentence fragment")
    p.add_argument("--format", choices=("table","jsonl","text","summary","fragment"), default="table")
    args = p.parse_args()
    if args.format == "fragment" and args.sent_id is None:
        p.error("--format fragment extracts one sentence and requires --sent-id")
    try:
        with (nullcontext(sys.stdin.buffer) if args.file == "-" else open(args.file, "rb")) as stream:
            return run(args, stream)
    except BrokenPipeError:
        return 0
    except InputError as exc:
        print(f"line {exc.line}: {exc.reason}", file=sys.stderr)
    except OSError as exc:
        print(str(exc), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
