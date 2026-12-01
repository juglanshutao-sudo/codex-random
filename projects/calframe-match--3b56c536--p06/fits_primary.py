"""Read value cards from conventional, uncompressed 2-D primary image HDUs."""
import os
import re

BLOCK = 2880
CARD = 80


def literal(text):
    text = text.lstrip()
    if not text.startswith("'"):
        return text.partition("/")[0].strip()
    pos, chars = 1, []
    while pos < len(text):
        char = text[pos]
        pos += 1
        if char == "'":
            if text[pos:pos + 1] != "'":
                rest = text[pos:].strip()
                if rest and not rest.startswith("/"):
                    raise ValueError("unexpected text after quoted FITS value")
                return "".join(chars).rstrip()
            pos += 1
        chars.append(char)
    raise ValueError("unterminated FITS string")


def read_primary(path):
    values, first = {}, []
    with open(path, "rb") as file:
        for _ in range(1024):
            block = file.read(BLOCK)
            if len(block) != BLOCK:
                raise ValueError("truncated FITS header or missing END card")
            for start in range(0, BLOCK, CARD):
                try:
                    line = block[start:start + CARD].decode("ascii")
                except UnicodeDecodeError as exc:
                    raise ValueError("non-ASCII FITS header") from exc
                key = line[:8].rstrip()
                if key == "END" and not line[8:].strip():
                    break
                if len(first) < 5:
                    first.append(key)
                if line[8:10] == "= ":
                    values.setdefault(key, []).append(literal(line[10:]))
            else:
                continue
            break
        else:
            raise ValueError("primary header exceeds 1024 FITS blocks")
        if first != ["SIMPLE", "BITPIX", "NAXIS", "NAXIS1", "NAXIS2"]:
            raise ValueError("expected a standard two-dimensional primary image")
        def integer(key):
            vals = values.get(key, [])
            if len(vals) != 1 or not re.fullmatch(r"[+-]?\d+", vals[0]):
                raise ValueError("invalid FITS structural keyword " + key)
            return int(vals[0])
        if values.get("SIMPLE") != ["T"] or integer("NAXIS") != 2 or "T" in values.get("GROUPS", []):
            raise ValueError("expected SIMPLE primary 2-D image")
        bits, width, height = (integer(k) for k in ("BITPIX", "NAXIS1", "NAXIS2"))
        if bits not in (8, 16, 32, 64, -32, -64) or min(width, height) < 1:
            raise ValueError("unsupported pixel format or empty primary image")
        nbytes = width * height * (abs(bits) // 8)
        if os.fstat(file.fileno()).st_size < file.tell() + ((nbytes + BLOCK - 1) // BLOCK) * BLOCK:
            raise ValueError("truncated primary image data or missing FITS padding")
    return values
