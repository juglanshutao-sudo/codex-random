"""Inspect the physical lines of a MIME part and export a reproducible proof."""
import argparse
import base64
import binascii
from dataclasses import asdict, dataclass
from email import policy
from email.parser import BytesParser
import hashlib
import json
import os
import quopri
from pathlib import Path
import re
import sys
import tempfile
import unicodedata


class ProofError(ValueError):
    pass


def parts(raw):
    root = BytesParser(policy=policy.default).parsebytes(raw)
    found = {}

    def visit(node, address, attached=False):
        attached = attached or node.get_content_disposition() == "attachment"
        if node.defects:
            raise ProofError(f"MIME {address or 'root'}: {node.defects[0].__class__.__name__}")
        if node.get_content_maintype() == "multipart":
            for i, child in enumerate(node.iter_parts(), 1):
                visit(child, f"{address}.{i}" if address else str(i), attached)
        elif node.get_content_type() == "text/plain":
            found[address or "1"] = (node, attached)

    visit(root, "")
    return found


def select(found, address):
    if address is not None:
        if address not in found:
            raise ProofError(f"no text/plain part {address}; choices: {', '.join(found) or 'none'}")
        return address, found[address][0]
    choices = [key for key, (_, attached) in found.items() if not attached]
    if len(choices) != 1:
        raise ProofError("use --part to select a text/plain part; choices: " + (", ".join(found) or "none"))
    return choices[0], found[choices[0]][0]


def decode(node):
    header = node.get("Content-Transfer-Encoding")
    if header is not None and header.defects:
        raise ProofError("invalid Content-Transfer-Encoding field")
    encoding = header.cte if header is not None else "7bit"
    if len(node.get_all("Content-Type", [])) > 1 or len(node.get_all("Content-Transfer-Encoding", [])) > 1:
        raise ProofError("ambiguous duplicate MIME headers")
    charset = node.get_content_charset() or "us-ascii"
    if encoding == "base64":
        payload = re.sub(r"[ \r\n\t]+", "", node.get_payload())
        try:
            raw = base64.b64decode(payload, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ProofError("invalid base64") from exc
    elif encoding == "quoted-printable":
        try:
            payload = node.get_payload().encode("ascii")
        except UnicodeEncodeError as exc:
            raise ProofError("non-ASCII quoted-printable transfer") from exc
        payload = re.sub(rb"[ \t]+(?=\r?\n|\Z)", b"", payload)
        if re.search(rb"=(?![0-9A-Fa-f]{2}|\r?\n)", payload):
            raise ProofError("invalid quoted-printable escape")
        raw = quopri.decodestring(payload)
    elif encoding in {"7bit", "8bit", "binary"}:
        raw = node.get_payload(decode=True)
        if encoding == "7bit" and not raw.isascii():
            raise ProofError("non-ASCII octets declared as 7bit")
    else:
        raise ProofError(f"unsupported Content-Transfer-Encoding {encoding!r}")
    try:
        body = raw.decode(charset, errors="strict")
    except (UnicodeError, LookupError) as exc:
        raise ProofError(f"cannot decode body as {charset}: {exc}") from exc
    if "\x00" in body:
        raise ProofError("NUL in text body")
    return body, charset, encoding


@dataclass
class Unit:
    kind: str
    depth: int
    text: str
    first: int
    last: int
    end_reason: str


def physical(body):
    if body == "":
        return [], False
    lines = re.split(r"\r\n|\n|\r", body)
    terminated = lines[-1] == ""
    if terminated:
        lines.pop()
    return lines, terminated


def analyze(lines, flowed, delsp):
    units, evidence, warnings = [], [], []
    pending = []
    first, level = 0, 0

    def finish(last, reason):
        units.append(Unit("paragraph", level, "".join(pending), first, last, reason))
        pending.clear()
        if reason != "fixed-line":
            warnings.append({"line": last, "code": reason})

    for n, line in enumerate(lines, 1):
        depth = len(line) - len(line.lstrip(">")) if flowed else 0
        bare = line[depth:]
        stuffed = flowed and bare.startswith(" ")
        content = bare[int(stuffed):]
        signature = flowed and content == "-- "
        soft = flowed and not signature and content.endswith(" ")
        role = "signature" if signature else "soft" if soft else "fixed"
        evidence.append({"line": n, "depth": depth, "stuffed": stuffed, "role": role,
                         "terminal_spaces": len(content) - len(content.rstrip(" ")),
                         "removed_delsp": soft and delsp})
        if pending and (signature or depth != level):
            finish(n - 1, "signature-after-soft" if signature else "quote-depth-change")
        if soft:
            if not pending:
                first, level = n, depth
            pending.append(content[:-1] if delsp else content)
        elif pending:
            pending.append(content)
            finish(n, "fixed-line")
        else:
            units.append(Unit(role, depth, content, n, n, role))
    if pending:
        finish(len(lines), "end-after-soft")
    return units, evidence, warnings


def cells(text):
    col = 0
    for ch in text:
        if ch == "\t":
            col += 8 - col % 8
        elif not (unicodedata.combining(ch) or unicodedata.category(ch) in {"Mn", "Me", "Cf"}):
            col += 2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1
    return col


def wire_line(depth, text):
    stuffing = " " if text.startswith((" ", ">", "From ")) else ""
    return ">" * depth + stuffing + text


def natural_chunks(text):
    # Delimit at ASCII spaces and between CJK characters; attach combining marks.
    start = 0
    for i, ch in enumerate(text[:-1], 1):
        following = text[i]
        if ch == " " or (unicodedata.east_asian_width(ch) in {"W", "F"} and
                         unicodedata.category(ch).startswith("L") and
                         unicodedata.category(following).startswith("L")):
            yield text[start:i]
            start = i
    yield text[start:]


def wrap(unit, width, warnings):
    """Return content fragments, without marker spaces or quote prefixes."""
    if unit.kind != "paragraph":
        return [unit.text]
    fragments, current = [], ""
    for chunk in natural_chunks(unit.text):
        if current and cells(wire_line(unit.depth, current + chunk + " ")) > width and current != "--":
            fragments.append(current)
            current = ""
        current += chunk
    fragments.append(current)
    prefix = ">" * unit.depth + (" " if unit.depth else "")
    if (any(cells(prefix + piece) > width for piece in fragments)
            or any(cells(line) > width for line in reflowed_lines(unit, fragments))):
        warnings.append({"line": unit.first, "code": "unbreakable-over-width"})
    return fragments


def reflowed_lines(unit, pieces):
    if unit.kind != "paragraph":
        return [wire_line(unit.depth, unit.text)]
    pieces = list(pieces)
    # Preserve the semantic distinction between paragraphs and standalone fixed lines.
    # Trailing literal spaces need an empty fixed terminator, as does a short paragraph.
    if len(pieces) == 1 or pieces[-1].endswith(" "):
        pieces.append("")
    wire = []
    for i, piece in enumerate(pieces):
        soft = i < len(pieces) - 1
        if soft and piece == "--":
            wire.append(wire_line(unit.depth, "- "))
            piece = "-"
        wire.append(wire_line(unit.depth, piece + (" " if soft else "")))
    return wire


def mime(lines, flowed, terminated):
    body = ("\r\n".join(lines) + ("\r\n" if terminated and lines else "")).encode()
    transport = "7bit"
    if not body.isascii() or any(len(line.encode()) > 998 for line in lines):
        transport = "base64"
        body = base64.encodebytes(body).replace(b"\n", b"\r\n")
    elif any(line.endswith((" ", "\t")) for line in lines):
        # Protect semantic trailing whitespace against transfer-layer padding removal.
        transport = "quoted-printable"
        body = quopri.encodestring(body, quotetabs=True)
    params = "format=flowed; DelSp=yes" if flowed else "format=fixed"
    header = f"MIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8; {params}\r\n"
    return (header + f"Content-Transfer-Encoding: {transport}\r\n\r\n").encode("ascii") + body


def proof(raw, address, width):
    key, node = select(parts(raw), address)
    body, charset, encoding = decode(node)
    flowed = str(node.get_param("format")).lower() == "flowed"
    delsp = flowed and str(node.get_param("delsp")).lower() == "yes"
    lines, terminated = physical(body)
    units, evidence, warnings = analyze(lines, flowed, delsp)
    display, wire, table = [], [], []
    for unit in units:
        pieces = wrap(unit, width, warnings)
        prefix = ">" * unit.depth + (" " if unit.depth else "")
        first_display, first_wire = len(display) + 1, len(wire) + 1
        display.extend(prefix + p for p in pieces)
        if flowed:
            wire.extend(reflowed_lines(unit, pieces))
        else:
            wire.append(unit.text)
        table.append({**asdict(unit), "display_lines": [first_display, len(display)],
                      "mime_body_lines": [first_wire, len(wire)]})
        if unit.kind == "fixed" and cells(prefix + unit.text) > width:
            warnings.append({"line": unit.first, "code": "fixed-over-width"})
    # A final blank fixed terminator requires its CRLF even when the source lacked one.
    encoded = mime(wire, flowed, terminated or bool(wire and wire[-1] == ""))
    report = {"source_sha256": hashlib.sha256(raw).hexdigest(), "part": key, "charset": charset,
              "transfer": encoding, "format": "flowed" if flowed else "fixed", "delsp": delsp,
              "width": width, "source_terminated": terminated, "physical": evidence,
              "units": table, "warnings": warnings}
    return "\n".join(display) + ("\n" if terminated and display else ""), encoded, report


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="cmd", required=True)
    subs.add_parser("parts", help="list eligible MIME part addresses").add_argument("input", type=Path)
    p = subs.add_parser("proof", help="write proof.txt, reflow.eml and ledger.json to a new directory")
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--part")
    p.add_argument("--width", type=int, default=72, choices=range(8, 999), metavar="8..998")
    args = cli.parse_args()
    try:
        data = args.input.read_bytes()
        if args.cmd == "parts":
            for key, (node, attached) in parts(data).items():
                print(key, node.get_content_type(), node.get_content_charset() or "us-ascii",
                      "attachment" if attached else "body", sep="\t")
            return
        if args.output.exists() or args.output.is_symlink():
            raise ProofError(f"output already exists: {args.output}")
        txt, eml, ledger = proof(data, args.part, args.width)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
            stage = Path(tmp) / "proof"
            stage.mkdir()
            (stage / "proof.txt").write_bytes(txt.encode())
            (stage / "reflow.eml").write_bytes(eml)
            (stage / "ledger.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
            os.rename(stage, args.output)
        print(f"{len(ledger['physical'])} source lines → {len(ledger['units'])} units; {args.output}")
    except (OSError, ValueError) as exc:
        cli.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    run()
