"""Line-preserving CIF 1.x reader for atom_site loops in structure files."""
from collections import namedtuple

Token = namedtuple("Token", "value line bare")
FIELDS = {"label", "occupancy", "disorder_assembly", "disorder_group"}


def tokens(text):
    if text.startswith("#\\#CIF_2.0"):
        raise ValueError("CIF 2.0 requires a CIF 2.0 reader")
    lines = iter(enumerate(text.splitlines(), 1))
    for number, line in lines:
        if line.startswith(";"):
            value = [line[1:]]
            for end, more in lines:
                if more.startswith(";"):
                    if more[1:].strip() and not more[1:].lstrip().startswith("#"):
                        raise ValueError(f"line {end}: text delimiter has trailing data")
                    break
                value.append(more)
            else:
                raise ValueError(f"line {number}: unterminated text field")
            yield Token("\n".join(value), number, False)
            continue
        i = 0
        while i < len(line):
            if line[i].isspace():
                i += 1
                continue
            if line[i] == "#":
                break
            start = i
            if line[i] in "'\"":
                quote = line[i]
                i += 1
                while i < len(line):
                    if line[i] == quote and (i + 1 == len(line) or line[i+1].isspace()):
                        break
                    i += 1
                if i == len(line):
                    raise ValueError(f"line {number}: unterminated quoted field")
                yield Token(line[start+1:i], number, False)
                i += 1
            else:
                while i < len(line) and not line[i].isspace():
                    i += 1
                yield Token(line[start:i], number, True)


def tag(t):
    return t.bare and t.value.startswith("_")


def control(t):
    v = t.value.lower()
    return t.bare and (tag(t) or v.startswith(("data_", "save_")) or
                       v in {"loop_", "global_", "stop_"})


def atom_field(name):
    key = name.lower().replace("_atom_site.", "_atom_site_")
    return key.removeprefix("_atom_site_") if key.startswith("_atom_site_") else ""


def read_blocks(text):
    stream = iter(tokens(text))
    current = next(stream, None)
    blocks, known = {}, set()
    block = None
    while current is not None:
        word, line = current.value.lower(), current.line
        if current.bare and word.startswith("data_"):
            if not word[5:] or word[5:] in known:
                raise ValueError(f"line {line}: empty or duplicate data block name")
            known.add(word[5:])
            block = current.value[5:]
            blocks[block] = []
            current = next(stream, None)
        elif block is None:
            raise ValueError(f"line {line}: expected data_block")
        elif current.bare and word == "loop_":
            tags = []
            current = next(stream, None)
            while current and tag(current):
                tags.append(current.value.lower())
                current = next(stream, None)
            fields = [(i, atom_field(t)) for i, t in enumerate(tags) if atom_field(t) in FIELDS]
            if not tags or len(set(tags)) != len(tags) or len({f for _, f in fields}) != len(fields):
                raise ValueError(f"line {line}: empty or duplicate loop columns")
            row = []
            while current and not control(current):
                row.append(current)
                if len(row) == len(tags):
                    if fields:
                        values = {field: row[i] for i, field in fields}
                        blocks[block].append((row[0].line, values))
                    row = []
                current = next(stream, None)
            if row:
                raise ValueError(f"line {row[0].line}: incomplete loop row, expected {len(tags)} columns")
            if current and current.bare and current.value.lower() == "stop_":
                current = next(stream, None)
        elif tag(current):
            if atom_field(word) in FIELDS:
                raise ValueError(f"line {line}: atom_site data must be in one labeled loop")
            value = next(stream, None)
            if value is None or control(value):
                raise ValueError(f"line {line}: missing value for {word}")
            current = next(stream, None)
        else:
            raise ValueError(f"line {line}: unexpected token {current.value[:45]!r}")
    if not any(blocks.values()):
        raise ValueError("no atom_site rows found in any data block")
    return blocks
