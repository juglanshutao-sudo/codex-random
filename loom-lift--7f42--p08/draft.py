"""Structural WIF 1.1 reader. All public coordinates use WIF's one-based indices."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re


class DraftError(ValueError):
    pass


@dataclass
class Draft:
    source: str
    fingerprint: str
    shafts: int
    threading: list
    raised: list
    treadling: list | None
    rising: bool
    tables: dict
    form: str

    def row(self, pick):
        up = self.raised[pick - 1]
        return bytes(shaft in up for shaft in self.threading)

    def origin(self, section, key):
        record = self.tables.get(section, {}).get(str(key))
        return f"[{section}]{key}@" + (f"L{record[1]}" if record else "default")

    def pick_records(self, pick):
        refs = []
        if "LIFTPLAN" in self.tables:
            refs.append(("LIFTPLAN", pick))
        if self.treadling is not None:
            refs.append(("TREADLING", pick))
            refs.extend(("TIEUP", t) for t in sorted(self.treadling[pick - 1]))
        return refs

    def trace_pick(self, pick):
        return " ".join(self.origin(section, k) for section, k in self.pick_records(pick))

    def crossing(self, pick, end):
        if not (1 <= pick <= len(self.raised) and 1 <= end <= len(self.threading)):
            raise DraftError(f"trace outside cloth: picks 1..{len(self.raised)}, ends 1..{len(self.threading)}")
        shaft = self.threading[end - 1]
        records = []
        for section, key in [("THREADING", end), *self.pick_records(pick)]:
            record = self.tables[section].get(str(key))
            records.append({"section": section, "key": key, "line": record[1] if record else None,
                            "value": record[0] if record else "0 (default)"})
        return {"input": self.source, "input_sha256": self.fingerprint, "pick": pick, "end": end,
                "shaft": shaft, "front": "warp" if shaft in self.raised[pick - 1] else "weft",
                "source_shed": "rising" if self.rising else "sinking",
                "raised_shafts": sorted(self.raised[pick - 1]), "encoding": self.form, "records": records}


def parse_tables(text):
    tables = {}
    section = None
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith((";", "#")):
            continue
        match = re.fullmatch(r"\[([^\[\]]+)\]", line)
        if match:
            section = match[1].strip().upper()
            if section in tables:
                raise DraftError(f"L{line_no}: duplicate [{section}]")
            tables[section] = {}
            continue
        if section is None or "=" not in line:
            raise DraftError(f"L{line_no}: expected [SECTION] or key=value")
        key, value = line.split("=", 1)
        key = key.strip().upper()
        if not key or key in tables[section]:
            raise DraftError(f"L{line_no}: empty or duplicate key [{section}]{key}")
        tables[section][key] = (value.strip(), line_no)
    return tables


def number(s, low, high, where):
    if not re.fullmatch(r"[0-9]{1,8}", s) or not low <= int(s) <= high:
        raise DraftError(f"{where}: expected integer {low}..{high}, got {s!r}")
    return int(s)


def load(path):
    path = Path(path)
    with path.open("rb") as f:
        raw = f.read(4_194_305)
    if len(raw) > 4_194_304:
        raise DraftError("WIF exceeds 4 MiB")
    try:
        tables = parse_tables(raw.decode("utf-8-sig"))
    except UnicodeDecodeError:
        tables = parse_tables(raw.decode("latin-1"))

    def field(section, key, default=None):
        record = tables.get(section, {}).get(key)
        if record:
            return record[0]
        if default is None:
            raise DraftError(f"missing [{section}]{key}")
        return default

    if field("WIF", "VERSION") != "1.1":
        raise DraftError("requires [WIF]Version=1.1")
    shafts = number(field("WEAVING", "SHAFTS"), 1, 64, "[WEAVING]Shafts")
    ends = number(field("WARP", "THREADS"), 1, 4096, "[WARP]Threads")
    picks = number(field("WEFT", "THREADS"), 1, 4096, "[WEFT]Threads")
    if ends * picks > 1_048_576:
        raise DraftError("drawdown exceeds 1,048,576 cells")
    shed = field("WEAVING", "RISING SHED", "true").lower()
    if shed not in ("yes", "true", "on", "1", "no", "false", "off", "0"):
        raise DraftError("invalid boolean [WEAVING]Rising Shed")
    rising = shed in ("yes", "true", "on", "1")
    direct = "LIFTPLAN" in tables
    tied = "TIEUP" in tables and "TREADLING" in tables
    if ("TIEUP" in tables) != ("TREADLING" in tables):
        raise DraftError("incomplete treadle encoding: need [TIEUP] and [TREADLING]")
    if not (direct or tied):
        raise DraftError("missing [LIFTPLAN] or [TIEUP] + [TREADLING]")
    treadles = number(field("WEAVING", "TREADLES", "0"), 1 if tied else 0, 64, "[WEAVING]Treadles")

    def rows(section, count, maximum):
        if section not in tables:
            raise DraftError(f"missing [{section}]")
        result = [frozenset()] * count
        for key, (value, lineno) in tables[section].items():
            where = f"L{lineno} [{section}]{key}"
            index = number(key, 1, count, where)
            if key != str(index):
                raise DraftError(f"{where}: use canonical row number {index}")
            if value in ("", "0"):
                continue
            cells = [number(v.strip(), 1, maximum, where) for v in value.split(",")]
            if len(cells) != len(set(cells)):
                raise DraftError(f"{where}: repeated entry")
            result[index - 1] = frozenset(cells)
        return result

    threads = rows("THREADING", ends, shafts)
    for end, s in enumerate(threads, 1):
        if len(s) != 1:
            raise DraftError(f"[THREADING]{end}: exactly one shaft per end is required")
    threading = [next(iter(s)) for s in threads]
    lifted = rows("LIFTPLAN", picks, shafts) if direct else None
    pressed = rows("TREADLING", picks, treadles) if tied else None
    form = "liftplan"
    if tied:
        tieup = rows("TIEUP", treadles, shafts)
        calculated = [frozenset().union(*(tieup[t - 1] for t in ts)) for ts in pressed]
        form = "treadles"
        if direct:
            for pick, (a, b) in enumerate(zip(lifted, calculated), 1):
                if a != b:
                    shaft = min(a ^ b)
                    end = next((i for i, x in enumerate(threading, 1) if x == shaft), None)
                    refs = []
                    for section, k in [("LIFTPLAN", pick), ("TREADLING", pick)] + [
                            ("TIEUP", t) for t in sorted(pressed[pick - 1])]:
                        rec = tables[section].get(str(k))
                        refs.append(f"[{section}]{k}@" + (f"L{rec[1]}" if rec else "default"))
                    raise DraftError(f"conflict at pick {pick}, shaft {shaft}, first end {end or 'unused'}; "
                                     f"liftplan={sorted(a)}, treadle path={sorted(b)}; {' '.join(refs)}")
            form = "dual-verified"
        lifted = calculated
    universe = frozenset(range(1, shafts + 1))
    raised = lifted if rising else [universe - active for active in lifted]
    return Draft(path.name, sha256(raw).hexdigest(), shafts, threading, raised,
                 pressed, rising, tables, form)
