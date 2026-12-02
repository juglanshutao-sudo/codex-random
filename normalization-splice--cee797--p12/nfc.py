"""Unicode 17.0.0 streaming NFC. All public text offsets count scalar values."""
from __future__ import annotations

import gzip
from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
VERSION = "17.0.0"
S_BASE, L_BASE, V_BASE, T_BASE = 0xAC00, 0x1100, 0x1161, 0x11A7
L_COUNT, V_COUNT, T_COUNT = 19, 21, 28
N_COUNT = V_COUNT * T_COUNT
S_COUNT = L_COUNT * N_COUNT


def label(cp):
    return f"U+{cp:04X}"


def expand_range(spec):
    ends = spec.split("..")
    return range(int(ends[0], 16), int(ends[-1], 16) + 1)


class Tables:
    def __init__(self):
        self.ccc = {}
        self.decomp = {}
        self.excluded = set()
        with gzip.open(DATA / "DerivedNormalizationProps.txt.gz", "rt", encoding="utf8") as rows:
            for row in rows:
                fields = row.partition("#")[0].split(";")
                if len(fields) > 1 and fields[1].strip() == "Full_Composition_Exclusion":
                    self.excluded.update(expand_range(fields[0].strip()))
        with gzip.open(DATA / "UnicodeData.txt.gz", "rt", encoding="utf8") as rows:
            for row in rows:
                fields = row.split(";")
                cp = int(fields[0], 16)
                if int(fields[3]):
                    self.ccc[cp] = int(fields[3])
                if fields[5] and not fields[5].startswith("<"):
                    self.decomp[cp] = tuple(int(x, 16) for x in fields[5].split())
        self.pairs = {decomp: cp for cp, decomp in self.decomp.items()
                      if len(decomp) == 2 and cp not in self.excluded}

    def mapping(self, cp):
        index = cp - S_BASE
        if 0 <= index < S_COUNT:
            onset = L_BASE + index // N_COUNT
            vowel = V_BASE + index % N_COUNT // T_COUNT
            final = index % T_COUNT
            return (onset, vowel, T_BASE + final) if final else (onset, vowel)
        return self.decomp.get(cp)

    def pair(self, left, right):
        if L_BASE <= left < L_BASE + L_COUNT and V_BASE <= right < V_BASE + V_COUNT:
            return S_BASE + (left - L_BASE) * N_COUNT + (right - V_BASE) * T_COUNT
        if S_BASE <= left < S_BASE + S_COUNT and (left - S_BASE) % T_COUNT == 0:
            if T_BASE < right < T_BASE + T_COUNT:
                return left + right - T_BASE
        return self.pairs.get((left, right))


@cache
def tables():
    return Tables()


@dataclass(frozen=True, slots=True)
class Unit:
    cp: int
    source: tuple[int, ...] = ()

    def record(self):
        return {"cp": label(self.cp), "source": list(self.source)}


def units_text(units):
    return "".join(chr(unit.cp) for unit in units)


class StreamNFC:
    """feed returns stable text; finish emits the remaining segment and closes the stream."""
    def __init__(self, *, trace=False):
        self.table = tables()
        self.starter = None
        self.marks = []
        self.closed = False
        self.offset = 0
        self.events = [] if trace else None
        self.output_units = [] if trace else None
        self.peak_pending = 0

    @property
    def pending_count(self):
        return int(self.starter is not None) + len(self.marks)

    def pending_text(self):
        return (chr(self.starter.cp) if self.starter else "") + units_text(self.marks)

    def _join(self, left, right, cp):
        merged = Unit(cp, tuple(dict.fromkeys(left.source + right.source)))
        if self.events is not None:
            self.events.append(dict(kind="compose", left=left.record(), right=right.record(),
                                    result=merged.record()))
        return merged

    def _settle(self):
        """Finish ordering and composition up to the next decomposed starter or EOF."""
        marks = self.marks
        self.marks = []
        if len(marks) > 1:
            before = list(marks) if self.events is not None else None
            marks.sort(key=lambda unit: self.table.ccc[unit.cp])
            if before is not None and before != marks:
                self.events.append(dict(kind="reorder", before=[u.record() for u in before],
                                        after=[u.record() for u in marks]))
        starter = self.starter
        self.starter = None
        if starter is None:
            return marks
        rest = []
        last_class = 0
        for mark in marks:
            ccc = self.table.ccc[mark.cp]
            composite = self.table.pair(starter.cp, mark.cp)
            if composite is not None and last_class < ccc:
                starter = self._join(starter, mark, composite)
            else:
                if composite is not None and self.events is not None:
                    self.events.append(dict(kind="blocked", left=starter.record(),
                                            right=mark.record(), blocker=rest[-1].record(),
                                            blocking_ccc=last_class, right_ccc=ccc))
                rest.append(mark)
                last_class = ccc
        return [starter, *rest]

    def _accept(self, cp, source, emitted):
        mapping = self.table.mapping(cp)
        if mapping:
            if self.events is not None:
                self.events.append(dict(kind="decompose", cp=label(cp), source=list(source),
                                        mapping=list(map(label, mapping)),
                                        excluded=cp in self.table.excluded))
            for child in mapping:
                self._accept(child, source, emitted)
            return
        unit = Unit(cp, source)
        if cp in self.table.ccc:
            self.marks.append(unit)
        else:
            previous = self._settle()
            # CCC=0 still permits adjacency composition (Jamo, Bengali signs, etc.).
            if len(previous) == 1 and previous[0].cp not in self.table.ccc:
                combined = self.table.pair(previous[0].cp, cp)
                if combined is not None:
                    self.starter = self._join(previous[0], unit, combined)
                    return
            if self.events is not None and len(previous) > 1 and previous[0].cp not in self.table.ccc:
                if self.table.pair(previous[0].cp, cp) is not None:
                    blocker = previous[-1]
                    self.events.append(dict(kind="blocked", left=previous[0].record(),
                                            right=unit.record(), blocker=blocker.record(),
                                            blocking_ccc=self.table.ccc[blocker.cp], right_ccc=0))
            emitted.extend(previous)
            self.starter = unit
        self.peak_pending = max(self.peak_pending, self.pending_count)

    def _release(self, units):
        if self.output_units is not None:
            self.output_units.extend(units)
        return units_text(units)

    def feed(self, text: str) -> str:
        if self.closed:
            raise ValueError("feed after finish")
        if not isinstance(text, str):
            raise TypeError("feed expects str")
        # Validate the complete chunk before changing state.
        for index, char in enumerate(text):
            if 0xD800 <= ord(char) <= 0xDFFF:
                raise ValueError(f"surrogate at scalar offset {self.offset + index}")
        emitted = []
        for char in text:
            source = (self.offset,) if self.events is not None else ()
            self._accept(ord(char), source, emitted)
            self.offset += 1
        return self._release(emitted)

    def finish(self) -> str:
        if self.closed:
            return ""
        self.closed = True
        return self._release(self._settle())


def normalize(text):
    normalizer = StreamNFC()
    return normalizer.feed(text) + normalizer.finish()
