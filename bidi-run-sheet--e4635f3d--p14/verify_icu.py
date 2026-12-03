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


# Values from ICU UCharDirection. Use ICU's character database in the oracle.
X9_CLASSES = {11, 12, 14, 15, 16, 18}
L1_TRAILING = {9, 19, 20, 21, 22}  # WS, FSI, LRI, RLI, PDI
SEPARATORS = {7, 8}  # B, S


def paragraph_to_line(levels, classes, base):
    """Independent L1 derivation from the native paragraph, in forward order."""
    result = list(levels)
    pending = []
    for j, cls in enumerate(classes):
        if cls in X9_CLASSES:
            result[j] = None
        elif cls in L1_TRAILING:
            pending.append(j)
        elif cls in SEPARATORS:
            for index in pending:
                result[index] = base
            pending = []
            result[j] = base
        else:
            pending = []
    for index in pending:
        result[index] = base
    return result


def classify(line, mapped, product, native, derived, direction, native_base):
    if mapped != line["visual_to_logical"]:
        raise ValueError(f"visual-order-mismatch at row starting {line['start']}: "
                         f"product {line['visual_to_logical']}, ICU {mapped}")
    if product == native == derived:
        return "exact"
    # A scalar in a mixed-direction line, incorrect independent L1 data, or a
    # nonuniform ICU result rules out ICU setLine's single-direction shortcut.
    visible = [value for value in product if value is not None]
    native_visible = [value for value in native if value is not None]
    if (product != native and len(native_visible) == len(visible) and
            [x is None for x in product] == [x is None for x in native] and
            direction in (0, 1) and visible and product == derived and
            all(value % 2 == direction for value in visible) and
            native_base % 2 == direction and
            all(value == native_base for value in native_visible)):
        return "equivalent-unidirectional-line"
    raise ValueError(f"normative-level-mismatch at row starting {line['start']}: "
                     f"product {product}, ICU line {native}, independently derived {derived}")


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
        self.direction = bind("ubidi_getDirection", I, P)
        self.char_direction = bind("u_charDirection", I, I)
        self.visual = bind("ubidi_getVisualMap", None, P, C.POINTER(I), C.POINTER(I))

    @staticmethod
    def check(status):
        if status.value > 0:
            raise ValueError("ICU error " + str(status.value))

    def validate(self, name, text, base, cuts):
        sheet = build(text, base, cuts)
        lines = 0
        equivalences = []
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
                    if u == v:
                        continue
                    self.set_line(para, u, v, line, C.byref(status))
                    self.check(status)
                    # Materialize L1 levels before retrieving the visual runs.
                    self.levels(line, C.byref(status))
                    self.check(status)
                    visual = (I * (v-u))()
                    self.visual(line, visual, C.byref(status))
                    self.check(status)
                    if sorted(visual) != list(range(v-u)):
                        raise ValueError(f"{name}: visual-order-mismatch in UTF-16 permutation")
                    # Collapse only contiguous halves and check that each logical scalar
                    # occurs once before projecting X9 away.
                    owners = []
                    for k in visual:
                        owner = unit_owner[u+k]
                        if not owners or owners[-1] != owner:
                            owners.append(owner)
                    if sorted(owners) != list(range(start, end)):
                        raise ValueError(f"{name}: visual-order-mismatch: split surrogate pair")
                    classes = [self.char_direction(ord(ch)) for ch in text[start:end]]
                    visible = [cls not in X9_CLASSES for cls in classes]
                    mapped = [j for j in owners if visible[j-start]]
                    product = [r["line_level"] for r in sheet["chars"][start:end]]
                    native = [self.level(line, offsets[j-a]-u) if visible[j-start] else None
                              for j in range(start, end)]
                    para_levels = [self.level(para, offsets[j-a]) for j in range(start, end)]
                    derived = paragraph_to_line(para_levels, classes, self.base(para))
                    classification = classify(record, mapped, product, native, derived,
                                              self.direction(line), self.base(line))
                    if classification != "exact":
                        equivalences.append(dict(line_start=start, line_end=end, classification=classification,
                                                 icu_direction=self.direction(line), classes=classes,
                                                 icu_paragraph=para_levels, independently_derived_L1=derived,
                                                 product_line=product, icu_line=native, visual_to_logical=mapped))
                    lines += 1
            finally:
                self.close(line)
                self.close(para)
        return dict(name=name, paragraph_count=len(sheet["paragraphs"]), lines_checked=lines,
                    scalars=len(text), base=base, breaks=cuts, exact_lines=lines-len(equivalences),
                    equivalent_lines=equivalences)


def main():
    root = Path(__file__).resolve().parent / "examples"
    cases = [
        ("before", (root/"before.txt").read_text(), "auto", [7,15,28]),
        ("after", (root/"after.txt").read_text(), "auto", [8,17,30]),
        ("internal L1 whitespace", "A אב  ג! B", "ltr", [6]),
        ("combining and supplementary RTL", "xy (א\u05b0𞤀) 12", "ltr", []),
        ("nested isolates", "א \u2066ID \u2067س٩\u2069 7\u2069 ג", "rtl", []),
        ("same-parity line flattening", "abc א🙂 ב٣ x", "ltr", [4,8]),
        ("odd line flattening inside nested isolates", "A \u2067א\u2067גד\u2069ב\u2069 X", "ltr", [5,7]),
        ("supplementary RTL trace", (root/"mixed.txt").read_text(), "ltr", [11]),
        ("CRLF plus LS", "x \u2067א(ع١)\u2069🙂\r\nZ\u2069\u2028عِ", "auto", [5]),
        ("X9 controls", "x \u202bא 7\u202c y", "ltr", []),
    ]
    oracle = Oracle()
    results = [oracle.validate(*case) for case in cases]
    count = sum(r["lines_checked"] for r in results)
    equivalent = sum(len(r["equivalent_lines"]) for r in results)
    print(json.dumps(dict(icu=oracle.version, unicode=oracle.ucd, lines=count,
                          exact=count-equivalent, equivalent=equivalent, checked=results), indent=2))


if __name__ == "__main__":
    main()
