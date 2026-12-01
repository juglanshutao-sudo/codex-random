"""Read civil-time intervals from a compiled TZif and invert them at microsecond precision."""
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import io
from pathlib import Path
import re
import struct
from zoneinfo import TZPATH, ZoneInfo
from importlib import resources

EPOCH = datetime(1970, 1, 1)
US = 1_000_000
LIMIT = 16 * 1024 * 1024
OFFSET_BOUND = 26 * 3600
CIVIL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[ T][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?")

def civil_us(value):
    if not CIVIL.fullmatch(value):
        raise ValueError("expected YYYY-MM-DDTHH:MM[:SS[.ffffff]] without an offset")
    local = datetime.fromisoformat(value)
    if not 2 <= local.year <= 9998:
        raise ValueError("supported local years are 0002 through 9998")
    return (local - EPOCH) // timedelta(microseconds=1)

def stamp(us):
    return (EPOCH + timedelta(microseconds=us)).isoformat() + "Z"

def load_bytes(zone, file):
    if file is not None:
        path = Path(file)
        label = str(path)
    else:
        if not zone or any(part in {"", ".", ".."} for part in zone.split("/")) or "\\" in zone:
            raise ValueError("invalid IANA zone key")
        path = next((p for root in TZPATH if (p := Path(root) / zone).is_file()), None)
        if path is None:
            try:
                path = resources.files("tzdata.zoneinfo").joinpath(*zone.split("/"))
            except ImportError:
                raise ValueError(f"zone {zone!r} unavailable; supply --tzif or install tzdata") from None
        label = zone
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("TZif file exceeds 16 MiB")
    return label, data

@dataclass(frozen=True)
class Type:
    offset: int
    dst: bool
    name: str

@dataclass(frozen=True)
class Candidate:
    utc: int
    offset: int
    name: str
    source: str

def block(data, at, width):
    if len(data) < at + 44 or data[at:at + 4] != b"TZif":
        raise ValueError("missing or truncated TZif header")
    version = data[at + 4:at + 5]
    if version not in (b"\0", b"2", b"3", b"4"):
        raise ValueError("unrecognized TZif version")
    ut, std, leaps, n, k, chars = struct.unpack_from(">6I", data, at + 20)
    if not 1 <= k <= 256 or not chars or std not in (0, k) or ut not in (0, k):
        raise ValueError("invalid TZif header counts")
    start = at + 44
    end = start + n * (width + 1) + k * 6 + chars + leaps * (width + 4) + std + ut
    if end > len(data):
        raise ValueError("TZif counts exceed file length")
    return version, start, end, (n, k, chars, leaps)

class Zone:
    def __init__(self, label, data):
        version, start, end, counts = block(data, 0, 4)
        width = 4
        self.footer = None
        if version != b"\0":
            next_version, start, end, counts = block(data, end, 8)
            if version != next_version:
                raise ValueError("TZif version mismatch between blocks")
            width = 8
            frame = data[end:]
            if not re.fullmatch(rb"\n[ -~]*\n", frame):
                raise ValueError("invalid TZif footer framing")
            self.footer = frame[1:-1].decode("ascii")
        elif end != len(data):
            raise ValueError("unexpected data after TZif v1 block")
        n, k, chars, leaps = counts
        if leaps:
            raise ValueError("leap-aware TZif is unsupported; select a POSIX-timescale zone")
        fmt = "q" if width == 8 else "i"
        self.times = struct.unpack_from(f">{n}{fmt}", data, start)
        if any(a >= b for a, b in zip(self.times, self.times[1:])):
            raise ValueError("TZif transition times must increase")
        start += n * width
        self.indices = data[start:start+n]
        if any(i >= k for i in self.indices):
            raise ValueError("TZif transition references a missing time type")
        start += n
        names = data[start + 6*k:start + 6*k + chars]
        self.types = []
        for off, dst, name_at in struct.iter_unpack(">iBB", data[start:start + 6*k]):
            nul = names.find(b"\0", name_at)
            if dst > 1 or nul < 0 or abs(off) >= OFFSET_BOUND:
                raise ValueError("invalid or unsupported TZif time type")
            self.types.append(Type(off, bool(dst), names[name_at:nul].decode("ascii")))
        self.offsets = {t.offset for t in self.types}
        self.tail = None
        if self.footer:
            # Give zoneinfo only the on-file rule. This avoids its historical
            # type-0 heuristics and its fallback past an empty footer.
            header = b"TZif" + version + bytes(15) + struct.pack(">6I", 0, 0, 0, 0, 1, 4)
            flat = header + struct.pack(">iBB", 0, 0, 0) + b"UTC\0"
            self.tail = ZoneInfo.from_file(io.BytesIO(flat + flat + frame))
        self.label = label
        self.sha256 = hashlib.sha256(data).hexdigest()
        self.version = "1" if version == b"\0" else version.decode()

    def source(self, second):
        i = bisect_right(self.times, second)
        if i == len(self.times) and self.tail:
            return None, "footer"
        if self.times and i == len(self.times):
            return None, "unspecified"
        t = self.types[self.indices[i-1] if i else 0]
        return t, ("unspecified" if t.name == "-00" else ("table" if i else "type-0"))

    def invert(self, local):
        offsets = set(self.offsets)
        if self.tail:
            naive = EPOCH + timedelta(microseconds=local)
            for fold in (0, 1):
                value = naive.replace(tzinfo=self.tail, fold=fold).utcoffset()
                offsets.add(value // timedelta(seconds=1))
        candidates = []
        for offset in sorted(offsets, reverse=True):
            utc = local - offset * US
            t, source = self.source(utc // US)
            if source == "footer":
                instant = (EPOCH + timedelta(microseconds=utc)).replace(tzinfo=timezone.utc)
                wall = instant.astimezone(self.tail)
                t = Type(wall.utcoffset() // timedelta(seconds=1), bool(wall.dst()), wall.tzname())
            if source != "unspecified" and t and t.name != "-00" and t.offset == offset:
                candidates.append(Candidate(utc, offset, t.name, source))
        # Unknown UTC intervals can hide additional solutions even if a known
        # candidate exists nearby. Check every interval within the offset envelope.
        lo = local // US - OFFSET_BOUND
        hi = local // US + OFFSET_BOUND
        points = [lo, *self.times[bisect_right(self.times, lo):bisect_right(self.times, hi)]]
        unknown = any(self.source(s)[1] == "unspecified" for s in points)
        if self.tail and "<-00>" in self.footer and self.source(hi)[1] == "footer":
            unknown = True
        return candidates, unknown
