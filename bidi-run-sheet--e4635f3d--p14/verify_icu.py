"""Independent ICU UTF-16 paragraph + line oracle for selected real text."""
import ctypes as C
from ctypes.util import find_library
import json
from pathlib import Path
import re
from layout import UCD, build

P = C.c_void_p
I = C.c_int32
U = C.c_uint16
B = C.c_uint8


class Oracle:
    def __init__(self):
        name = find_library("icuuc")
        if not name:
            raise ValueError("install libicuuc (validation only)")
        suffix = re.search(r"\.so\.(\d+)", name)
        self.lib = C.CDLL(name)
        def bind(name, result, *types):
            fn = getattr(self.lib, name + ("_" + suffix[1] if suffix else ""))
            fn.restype, fn.argtypes = result, types
            return fn
        def version(symbol):
            data = (B * 4)()
            bind(symbol, None, C.POINTER(B))(data)
            return list(data)
        self.version = version("u_getVersion")
        self.ucd = version("u_getUnicodeVersion")
        if self.ucd[:3] != list(map(int, UCD.split("."))):
            raise ValueError("ICU data version differs from the sheet")
        self.open = bind("ubidi_open", P)
        self.close = bind("ubidi_close", None, P)
        self.set_para = bind("ubidi_setPara", None, P, C.POINTER(U), I, B, C.POINTER(B), C.POINTER(I))
        self.set_line = bind("ubidi_setLine", None, P, I, I, P, C.POINTER(I))
        self.level = bind("ubidi_getLevelAt", B, P, I)
        self.levels = bind("ubidi_getLevels", C.POINTER(B), P, C.POINTER(I))
        self.base = bind("ubidi_getParaLevel", B, P)
        self.visual = bind("ubidi_getVisualMap", None, P, C.POINTER(I), C.POINTER(I))

    @staticmethod
    def check(status):
        if status.value > 0:
            raise ValueError("ICU error " + str(status.value))

    def validate(self, name, text, base, cuts):
        sheet = build(text, base, cuts)
        lines = 0
        for p, paragraph in enumerate(sheet["paragraphs"]):
            a, b = paragraph["start"], paragraph["end"]
            if a == b:
                continue
            units = []
            offsets = [0]
            unit_owner = []
            for j, ch in enumerate(text[a:b], a):
                numeric = ord(ch)
                if numeric < 65536:
                    words = [numeric]
                else:
                    hi, lo = divmod(numeric - 65536, 1024)
                    words = [0xd800 + hi, 0xdc00 + lo]
                units.extend(words)
                unit_owner.extend([j] * len(words))
                offsets.append(len(units))
            native = (U * len(units))(*units)
            para, line = self.open(), self.open()
            try:
                status = I(0)
                self.set_para(para, native, len(units), {"auto":0xfe,"ltr":0,"rtl":1}[base], None, C.byref(status))
                self.check(status)
                if self.base(para) != paragraph["base_level"]:
                    raise ValueError(name + ": paragraph base mismatch")
                for record in sheet["lines"]:
                    if record["paragraph"] != p:
                        continue
                    start, end = record["start"], record["end"]
                    u, v = offsets[start-a], offsets[end-a]
                    self.set_line(para, u, v, line, C.byref(status))
                    self.check(status)
                    # Materialize L1 levels before retrieving the visual runs.
                    self.levels(line, C.byref(status))
                    self.check(status)
                    visual = (I * (v-u))()
                    self.visual(line, visual, C.byref(status))
                    self.check(status)
                    # ICU reorders UTF-16 units; collapse adjacent halves of one scalar.
                    mapped = []
                    for k in visual:
                        owner = unit_owner[u+k]
                        if sheet["chars"][owner]["line_level"] is not None and (not mapped or mapped[-1] != owner):
                            mapped.append(owner)
                    if mapped != record["visual_to_logical"]:
                        raise ValueError(f'{name}: visual mismatch on line {lines}: {mapped}')
                    for j in range(start, end):
                        expect = sheet["chars"][j]["line_level"]
                        if expect is not None and self.level(line, offsets[j-a]-u) != expect:
                            raise ValueError(f'{name}: level mismatch at logical {j}')
                    lines += 1
            finally:
                self.close(line)
                self.close(para)
        return dict(name=name, paragraph_count=len(sheet["paragraphs"]), lines_checked=lines,
                    scalars=len(text), base=base, breaks=cuts)


def main():
    root = Path(__file__).resolve().parent / "examples"
    cases = [
        ("before", (root/"before.txt").read_text(), "auto", [7,15,28]),
        ("after", (root/"after.txt").read_text(), "auto", [8,17,30]),
        ("internal L1 whitespace", "A אב  ג! B", "ltr", [6]),
        ("combining and supplementary RTL", "xy (א\u05b0𞤀) 12", "ltr", []),
        ("nested isolates", "א \u2066ID \u2067س٩\u2069 7\u2069 ג", "rtl", []),
        ("X9 controls", "x \u202bא 7\u202c y", "ltr", []),
    ]
    oracle = Oracle()
    results = [oracle.validate(*case) for case in cases]
    print(json.dumps(dict(icu=oracle.version, unicode=oracle.ucd, checked=results), indent=2))


if __name__ == "__main__":
    main()
