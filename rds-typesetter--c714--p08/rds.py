"""Evidence-preserving replay of complete four-block RDS groups."""
from dataclasses import asdict, dataclass, field
from hashlib import sha256
import re

# EBU/RDS G0 mapping. See docs/redsea-ISC.txt for the mapping's license.
HIGH = (
    "áàéèíìóòúùÑÇŞβ¡Ĳ" "âäêëîïôöûüñçşǧıĳ"
    "ªα©‰Ǧěňőπ€£$←↑→↓" "º¹²³±İńűµ¿÷°¼½¾§"
    "ÁÀÉÈÍÌÓÒÚÙŘČŠŽÐĿ" "ÂÄÊËÎÏÔÖÛÜřčšžđŀ"
    "ÃÅÆŒŷÝÕØÞŊŔĆŚŹŦð" "ãåæœŵýõøþŋŕćśźŧ "
)
SPECIAL = {0x0a:"\n", 0x1f:"\u00ad", 0x24:"¤", 0x5e:"―",
           0x60:"‖", 0x7e:"¯", 0x7f:" "}

def glyph(value):
    if value in SPECIAL:
        return SPECIAL[value]
    if value >= 128:
        return HIGH[value - 128]
    if value >= 32:
        return chr(value)
    return None

@dataclass
class Message:
    id: str
    pi: str
    group: str
    flag: int
    opened: int
    start_reason: str
    closed_by: int | None = None
    close_reason: str | None = None
    last_seen: int = 0
    groups: int = 0
    observations: dict = field(default_factory=dict)

    @property
    def width(self):
        return 4 if self.group == "2A" else 2

    def add(self, line, address, payload):
        self.last_seen = line
        self.groups += 1
        for index, value in enumerate(payload, address * self.width):
            self.observations.setdefault(index, {}).setdefault(value, []).append(line)

    def report(self):
        cells, conflicts, unsupported, missing, preview = [], [], [], set(), []
        boundary = "unknown"
        seen_end = False
        for offset in range(self.width * 16):
            address, lane = divmod(offset, self.width)
            wire = ("C.hi", "C.lo", "D.hi", "D.lo")[lane + (4 - self.width)]
            values = self.observations.get(offset, {})
            choices = [{"hex":f"{v:02X}", "lines":lines} for v, lines in sorted(values.items())]
            if not values:
                missing.add(address)
                display = "·"
            elif len(values) > 1:
                conflicts.append(offset)
                display = "×"
            else:
                value = next(iter(values))
                if value == 13:
                    display, boundary, seen_end = "CR", "CR", True
                else:
                    display = glyph(value)
                    if display is None:
                        unsupported.append(offset)
                        display = "�"
            cells.append({"offset":offset, "address":address, "wire":wire,
                          "display":display, "choices":choices})
            if seen_end:
                break
            preview.append(display)
        if not missing and boundary == "unknown":
            boundary = "capacity"
        if conflicts:
            status = "conflict"
        elif unsupported:
            status = "unsupported"
        elif missing:
            status = "partial"
        else:
            status = "ready"
        visible = "".join(preview)
        text = visible.rstrip(" ") if boundary == "capacity" else visible
        return {"id":self.id, "pi":self.pi, "group":self.group, "flag":self.flag,
                "start_line":self.opened, "start_reason":self.start_reason,
                "last_line":self.last_seen, "closed_by_line":self.closed_by,
                "close_reason":self.close_reason, "group_count":self.groups,
                "status":status, "boundary":boundary,
                "text":text if status == "ready" else None, "preview":visible,
                "missing_addresses":sorted(missing), "conflict_offsets":conflicts,
                "unsupported_offsets":unsupported, "cells":cells}

@dataclass(frozen=True)
class EditorialSplit:
    pi: str
    line: int
    reason: str

    def __post_init__(self):
        if not isinstance(self.pi, str) or not re.fullmatch("[0-9A-F]{4}", self.pi):
            raise ValueError("split PI must be four uppercase hex digits")
        if type(self.line) is not int or self.line <= 0:
            raise ValueError("split line must be a positive physical line number")
        if (not isinstance(self.reason, str) or not self.reason.strip()
                or len(self.reason) > 240 or not self.reason.isprintable()):
            raise ValueError("give the split a printable reason of 1–240 characters")

    @classmethod
    def from_argument(cls, spec):
        match = re.fullmatch(r"([0-9A-Fa-f]{4})@([0-9]+)=(.*)", spec, re.DOTALL)
        if not match:
            raise ValueError("--split expects PI@LINE=reason")
        pi, line, reason = match.groups()
        return cls(pi.upper(), int(line), reason.strip())

    def record(self):
        return asdict(self)

@dataclass
class Capture:
    digest: str
    messages: list = field(default_factory=list)
    events: list = field(default_factory=list)
    splits: list = field(default_factory=list)

    def get(self, identity):
        for msg in self.messages:
            if msg.id == identity.upper():
                return msg
        raise ValueError(f"unknown message {identity!r}")

HEX = r"[0-9a-fA-F]{4}"
GROUP = re.compile(rf"(?:{HEX}){{4}}|{HEX}(?:[ \t]+{HEX}){{3}}")

def capture(raw, at=None, splits=()):
    result = Capture(sha256(raw).hexdigest())
    active, counts = {}, {}
    anchors = {}
    for split in splits:
        if split.line in anchors:
            raise ValueError(f"duplicate split at line {split.line}")
        anchors[split.line] = split
    if at is not None and at < 0:
        raise ValueError("--at must be a nonnegative physical line")
    for lineno, raw_line in enumerate(raw.split(b"\n"), 1):
        if at is not None and lineno > at:
            break
        if lineno == 1:
            raw_line = raw_line.removeprefix(b"\xef\xbb\xbf")
        try:
            record = raw_line.decode("utf8").partition("#")[0].strip()
        except UnicodeDecodeError:
            raise ValueError(f"line {lineno}: expected UTF-8 hex input") from None
        split = anchors.pop(lineno, None)
        if not record:
            if split:
                raise ValueError(f"line {lineno}: split refers to a comment or blank line")
            continue
        if not GROUP.fullmatch(record):
            raise ValueError(f"line {lineno}: expected four four-digit hex words or 16 contiguous hex digits")
        packed = bytes.fromhex(record)
        a, b, c, _ = (int.from_bytes(packed[pos:pos+2], "big") for pos in range(0,8,2))
        pi, group = f"{a:04X}", f"{b >> 12}{'B' if b & 0x800 else 'A'}"
        event = {"line":lineno, "pi":pi, "group":group, "words":packed.hex(" ",2).upper()}
        result.events.append(event)
        if split and (pi != split.pi or group not in ("2A", "2B")):
            raise ValueError(f"line {lineno}: split requires group 2A/2B from PI {split.pi}")
        if group not in ("2A","2B"):
            continue
        flag, addr = (b >> 4) & 1, b & 15
        msg = active.get(pi)
        changes = []
        if msg is not None:
            if msg.group != group:
                changes.append("width")
            if msg.flag != flag:
                changes.append("flag")
        if split:
            if msg is None or changes:
                raise ValueError(f"line {lineno}: the source already establishes an epoch boundary")
            changes.append("editorial")
            event["split_reason"] = split.reason
            result.splits.append(split.record())
        if msg is None or changes:
            reason = "+".join(changes) or "first"
            if msg is not None:
                msg.closed_by, msg.close_reason = lineno, reason
            counts[pi] = counts.get(pi,0) + 1
            msg = Message(f"{pi}.{counts[pi]}", pi, group, flag, lineno, reason)
            result.messages.append(msg)
            active[pi] = msg
        payload = packed[4:] if group == "2A" else packed[6:]
        msg.add(lineno, addr, payload)
        event.update(id=msg.id, flag=flag, address=addr, payload=payload.hex().upper())
        if group == "2B" and c != a:
            event["note"] = "C' differs from A (ignored for text)"
    unseen = sorted(line for line in anchors if at is None or line <= at)
    if unseen:
        raise ValueError(f"split line {unseen[0]} lies beyond the input")
    return result
