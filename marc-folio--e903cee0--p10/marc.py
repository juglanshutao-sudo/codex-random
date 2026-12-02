"""ISO 2709 byte geometry and editable MARC21 UTF-8 field representation."""
import re

FT = b"\x1e"
RT = b"\x1d"
SD = b"\x1f"
INDICATOR = re.compile(rb"[0-9a-z ]")
LEADER_HINT = re.compile(rb"(?=[0-9]{5}[ -~]{4}a22[0-9]{5}[ -~]{3}4500)")


class Damage(ValueError):
    def __init__(self, code, offset, message):
        super().__init__(message)
        self.code = code
        self.offset = offset


def check_leader(raw, start):
    for i, value in enumerate(raw):
        if not 32 <= value <= 126:
            raise Damage("leader_ascii", start + i, "leader requires printable ASCII")
    if raw[9:10] != b"a":
        raise Damage("encoding", start + 9, "requires UTF-8 leader/09 'a'")
    if raw[10:12] != b"22":
        raise Damage("field_profile", start + 10, "requires two indicators and two-byte subfield identifiers")
    if raw[20:24] != b"4500":
        raise Damage("entry_map", start + 20, "requires MARC21 directory entry map 4500")


def number(raw, start, code):
    if not raw.isdigit():
        pos = next((i for i, x in enumerate(raw) if not 48 <= x <= 57), 0)
        raise Damage(code, start + pos, "expected ASCII decimal digits")
    return int(raw)


def valid_code(code):
    return 33 <= code <= 126 and not 65 <= code <= 90


def text_value(data, start):
    for i, c in enumerate(data):
        if c in (29, 30, 31):
            raise Damage("delimiter", start + i, "unexpected MARC delimiter in field text")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Damage("utf8", start + exc.start, "invalid UTF-8 sequence") from None


def read_field(tag, data, start):
    if tag.startswith("00"):
        return {"tag": tag, "value": text_value(data, start)}
    for i in range(2):
        if not INDICATOR.fullmatch(data[i:i+1]):
            raise Damage("indicators", start+i, "expected two lowercase, digit or space indicators")
    if data[2:3] != SD:
        raise Damage("subfield_start", start + 2, "expected a subfield delimiter after the indicators")
    subfields = []
    cursor = start + 3
    for chunk in data[3:].split(SD):
        if not chunk or not valid_code(chunk[0]):
            raise Damage("subfield_code", cursor, "subfield requires a lowercase, digit or graphic code")
        subfields.append([chr(chunk[0]), text_value(chunk[1:], cursor + 1)])
        cursor += len(chunk) + 1
    return {"tag": tag, "indicators": data[:2].decode(), "subfields": subfields}


def decode_at(data, start):
    """Read one record at an absolute offset in a bytes-like or memory-mapped file."""
    leader = data[start:start+24]
    if len(leader) < 24:
        raise Damage("truncated", len(data), "need 24 bytes for a leader")
    length = number(leader[:5], start, "record_length")
    check_leader(leader, start)
    if length < 39:
        raise Damage("record_length", start, "record too short for a leader, field and directory")
    end = start + length
    if end > len(data):
        raise Damage("truncated", len(data), f"leader declares record end at byte {end}")
    if data[end-1:end] != RT:
        raise Damage("record_terminator", end - 1, "missing record terminator 1D")
    base = number(leader[12:17], start + 12, "base_address")
    if not (37 <= base < length - 1) or (base - 25) % 12:
        raise Damage("base_address", start + 12, "base must follow one or more 12-byte entries and a terminator")
    if data[start+base-1:start+base] != FT:
        raise Damage("directory_terminator", start + base - 1, "missing directory terminator 1E")

    layout = []
    for pos in range(start + 24, start + base - 1, 12):
        raw_tag = data[pos:pos+3]
        number(raw_tag, pos, "tag")
        if raw_tag == b"000":
            raise Damage("tag", pos, "expected a three-digit bibliographic field tag 001–999")
        size = number(data[pos+3:pos+7], pos + 3, "field_length")
        offset = number(data[pos+7:pos+12], pos + 7, "field_offset")
        field_start = start + base + offset
        if size < 1 or field_start + size > end - 1:
            raise Damage("field_range", pos + 3, "field must fit inside the record including its terminator")
        layout.append(dict(tag=raw_tag.decode(), entry=pos, start=field_start,
                           end=field_start + size, length=size))
    physical = sorted(range(len(layout)), key=lambda index: layout[index]["start"])
    cursor = start + base
    for index in physical:
        field = layout[index]
        if field["start"] != cursor:
            raise Damage("field_coverage", field["entry"] + 7, "field ranges overlap or leave a gap")
        cursor = field["end"]
    if cursor != end - 1:
        raise Damage("field_coverage", cursor, "unreferenced bytes before record terminator")

    fields = []
    for field in layout:
        a, b = field["start"], field["end"] - 1
        if data[b:b+1] != FT:
            raise Damage("field_terminator", b, f"missing field terminator for tag {field['tag']}")
        fields.append(read_field(field["tag"], data[a:b], a))
    record = dict(leader=leader.decode("ascii"), fields=fields)
    if physical != list(range(len(layout))):
        record["storage_order"] = physical
    view = dict(status="ok", start=start, end=end, length=length, base=base,
                data_start=start + base, fields=layout)
    return record, view


def scan(data):
    """Yield good records or damaged intervals, resynchronizing at a validated leader."""
    start = 0
    while start < len(data):
        try:
            record, view = decode_at(data, start)
        except Damage as fault:
            # An intact terminator supplies a natural retry point. Search its prefix
            # for an obscured leader as well: a preceding record may have been cut.
            delimiter = data.find(RT, start)
            next_start = len(data) if delimiter == -1 else delimiter + 1
            for match in LEADER_HINT.finditer(data, start + 1, min(next_start + 24, len(data))):
                candidate = match.start()
                if candidate >= next_start:
                    break
                try:
                    decode_at(data, candidate)
                except Damage:
                    continue
                next_start = candidate
                break
            if fault.offset > next_start:
                fault = Damage("truncated", next_start, "damaged span ends before the declared record boundary")
            view = dict(status="damaged", start=start, end=next_start, code=fault.code,
                        offset=fault.offset, message=str(fault))
            record = None
        yield record, view
        start = view["end"]


def keys(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required) | set(optional):
        raise ValueError("expected keys " + ", ".join(required) +
                         (" (optional " + ", ".join(optional) + ")" if optional else ""))


def encoded_text(value):
    if not isinstance(value, str):
        raise ValueError("field and subfield text must be a string")
    if any(c in value for c in "\x1d\x1e\x1f"):
        raise ValueError("field text contains a reserved MARC delimiter")
    return value.encode("utf-8")


def encode_field(field):
    tag = field.get("tag") if isinstance(field, dict) else None
    if not isinstance(tag, str) or not re.fullmatch(r"[0-9]{3}", tag) or tag == "000":
        raise ValueError("expected a three-digit bibliographic field tag 001–999")
    if tag.startswith("00"):
        keys(field, ("tag", "value"))
        raw = encoded_text(field["value"])
    else:
        keys(field, ("tag", "indicators", "subfields"))
        indicators = field["indicators"]
        if not isinstance(indicators, str) or not re.fullmatch(r"[0-9a-z ]{2}", indicators):
            raise ValueError("indicators must be two lowercase letters, digits or spaces")
        subs = field["subfields"]
        if not isinstance(subs, list) or not subs:
            raise ValueError("expected at least one [code, text] subfield")
        chunks = [indicators.encode()]
        for pair in subs:
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError("expected [code, text] subfield pair")
            code, value = pair
            if not isinstance(code, str) or len(code) != 1 or not valid_code(ord(code)):
                raise ValueError("invalid ASCII subfield code")
            chunks.extend((SD, code.encode(), encoded_text(value)))
        raw = b"".join(chunks)
    if len(raw) + 1 > 9999:
        raise ValueError("field including terminator exceeds 9999 bytes")
    return raw + FT


def encode_record(record):
    keys(record, ("leader", "fields"), ("storage_order",))
    leader = record["leader"]
    if not isinstance(leader, str) or len(leader) != 24:
        raise ValueError("leader must be a 24-character ASCII string")
    header = bytearray(leader.encode("ascii"))
    check_leader(header, 0)
    fields = record["fields"]
    if not isinstance(fields, list) or not fields:
        raise ValueError("fields must be a nonempty array")
    payload = []
    for i, field in enumerate(fields, 1):
        try:
            payload.append(encode_field(field))
        except ValueError as exc:
            raise ValueError(f"field {i}: {exc}") from None
    order = record.get("storage_order", list(range(len(fields))))
    if (not isinstance(order, list) or len(order) != len(fields) or
            any(type(i) is not int for i in order) or set(order) != set(range(len(fields)))):
        raise ValueError("storage_order must be a permutation of zero-based field indices")
    base = 25 + 12 * len(fields)
    length = base + sum(map(len, payload)) + 1
    if length > 99999:
        raise ValueError("record exceeds 99999 bytes")
    header[:5] = f"{length:05d}".encode()
    header[12:17] = f"{base:05d}".encode()
    offsets = [0] * len(fields)
    cursor = 0
    for index in order:
        offsets[index] = cursor
        cursor += len(payload[index])
    directory = b"".join(f"{f['tag']}{len(p):04d}{o:05d}".encode()
                         for f, p, o in zip(fields, payload, offsets))
    return bytes(header) + directory + FT + b"".join(payload[i] for i in order) + RT


def identify_byte(data, view, offset):
    """Locate a physical byte in an already validated record or damaged span."""
    result = {"offset": offset, "record_start": view["start"], "record_end": view["end"]}
    if view["status"] == "damaged":
        return dict(result, part="damaged", diagnostic=view)
    if offset < view["start"] + 24:
        return dict(result, part="leader", leader_position=offset-view["start"])
    if offset == view["data_start"]-1:
        return dict(result, part="directory_terminator")
    if offset == view["end"]-1:
        return dict(result, part="record_terminator")
    for index, field in enumerate(view["fields"]):
        entry, begin, end = field["entry"], field["start"], field["end"]
        label = dict(result, tag=field["tag"], field_index=index)
        if entry <= offset < entry+12:
            column = offset-entry
            part = "tag" if column < 3 else "field_length" if column < 7 else "field_offset"
            return dict(label, part=part)
        if not begin <= offset < end:
            continue
        if offset == end-1:
            return dict(label, part="field_terminator")
        if field["tag"].startswith("00"):
            return dict(label, part="control_text", text_byte=offset-begin)
        if offset < begin+2:
            return dict(label, part=f"indicator_{1+offset-begin}")
        cursor = begin+2
        subfield = 0
        while cursor < end-1:
            following = data.find(SD, cursor+2, end-1)
            stop = end-1 if following < 0 else following
            if offset < stop:
                item = dict(label, subfield_index=subfield, code=chr(data[cursor+1]))
                if offset == cursor:
                    return dict(item, part="subfield_delimiter")
                if offset == cursor+1:
                    return dict(item, part="subfield_code")
                return dict(item, part="subfield_text", text_byte=offset-cursor-2)
            cursor = stop
            subfield += 1
    raise ValueError("offset outside validated layout")
