"""Scalar-level UAX #9 run sheet. Requires FriBidi with Unicode 16.0.0 data."""
import ctypes as C
from ctypes.util import find_library
from functools import lru_cache

UCD = "16.0.0"
EXAMPLES = dict(L="A", R="א", AL="ع", EN="1", ES="+", ET="$", AN="١", CS=",",
                NSM="\u0300", BN="\u2060", B="\n", S="\t", WS=" ", ON="!",
                LRE="\u202a", RLE="\u202b", PDF="\u202c", LRO="\u202d", RLO="\u202e",
                LRI="\u2066", RLI="\u2067", FSI="\u2068", PDI="\u2069")
X9 = frozenset(("BN", "LRE", "RLE", "PDF", "LRO", "RLO"))
OPEN = frozenset(("LRI", "RLI", "FSI"))
TRAIL = OPEN | {"WS", "PDI"}
C32, INT, LEVEL = C.c_uint32, C.c_int, C.c_int8
PTR = C.POINTER


class Engine:
    def __init__(self):
        path = find_library("fribidi")
        if not path:
            raise ValueError("install libfribidi0 with Unicode 16.0.0 data")
        self.lib = lib = C.CDLL(path)
        version = C.c_char_p.in_dll(lib, "fribidi_unicode_version").value.decode()
        if version != UCD:
            raise ValueError(f"FriBidi Unicode {version}; required {UCD}")
        info = C.c_char_p.in_dll(lib, "fribidi_version_info").value.decode()
        self.version = info.splitlines()[0]
        def bind(name, result, args):
            fn = getattr(lib, "fribidi_" + name)
            fn.argtypes = args
            fn.restype = result
            return fn
        gettype = bind("get_bidi_type", C32, [C32])
        self.types = bind("get_bidi_types", None, [PTR(C32), INT, PTR(C32)])
        self.brackets = bind("get_bracket_types", None, [PTR(C32), INT, PTR(C32), PTR(C32)])
        self.resolve = bind("get_par_embedding_levels_ex", LEVEL,
                            [PTR(C32), PTR(C32), INT, PTR(C32), PTR(LEVEL)])
        self.codes = {name: gettype(ord(ch)) for name, ch in EXAMPLES.items()}
        self.names = {v: k for k, v in self.codes.items()}

    def paragraph(self, text, base):
        """FriBidi resolves paired brackets and isolates on the whole paragraph."""
        n = len(text)
        if not n:
            return int(base == "rtl"), [], []
        chars = (C32 * n)(*map(ord, text))
        types, brackets, levels = (C32 * n)(), (C32 * n)(), (LEVEL * n)()
        self.types(chars, n, types)
        self.brackets(chars, n, types, brackets)
        direction = C32(self.codes[{"auto": "ON", "ltr": "L", "rtl": "R"}[base]])
        if not self.resolve(types, brackets, n, C.byref(direction), levels):
            raise ValueError("FriBidi paragraph analysis failed")
        classes = [self.names[t] for t in types]
        return int(direction.value == self.codes["R"]), classes, list(levels)


@lru_cache(maxsize=1)
def engine():
    return Engine()


def arrange(classes, resolved, base, steps=None):
    """Apply L1 and L2 to one line, omitting the X9 positions."""
    levels = list(resolved)
    reset = True
    for i in reversed(range(len(classes))):
        cls = classes[i]
        if cls in X9:
            levels[i] = None
        elif cls in ("S", "B"):
            levels[i] = base
            reset = True
        elif reset and cls in TRAIL:
            levels[i] = base
        else:
            reset = False
    order = [i for i, level in enumerate(levels) if level is not None]
    odds = [levels[i] for i in order if levels[i] % 2]
    if odds:
        highest = max(levels[i] for i in order)
        for threshold in range(highest, min(odds) - 1, -1):
            ranges = []
            start = None
            for j in range(len(order) + 1):
                if j < len(order) and levels[order[j]] >= threshold:
                    if start is None:
                        start = j
                elif start is not None:
                    order[start:j] = reversed(order[start:j])
                    if steps is not None and j-start > 1:
                        ranges.append([start, j])
                    start = None
            if steps is not None:
                steps.append((threshold, ranges, order.copy()))
    return levels, order


def paragraph_spans(text):
    # UCD 16.0 Bidi_Class=B; CRLF is one physical separator.
    start = 0
    for i, ch in enumerate(text):
        if ch in "\n\r\x1c\x1d\x1e\x85\u2029":
            if ch == "\r" and text[i+1:i+2] == "\n":
                continue
            yield start, i + 1
            start = i + 1
    yield start, len(text)


def isolations(classes, start, end):
    stack, spans, orphan = [], [], []
    for i, cls in enumerate(classes, start):
        if cls in OPEN:
            span = dict(kind=cls, open=i, pdi=None, end=end, depth=len(stack)+1)
            spans.append(span)
            stack.append(span)
        elif cls == "PDI":
            if stack:
                span = stack.pop()
                span.update(pdi=i, end=i+1)
            else:
                orphan.append(i)
    return spans, orphan


def token(ch, cls):
    controls = {" ":"SP", "\t":"TAB", "\r":"CR", "\n":"LF", "\x85":"NEL",
                "\u2028":"LS", "\u2029":"PS", "\u200e":"LRM", "\u200f":"RLM",
                "\u061c":"ALM", "\u200c":"ZWNJ", "\u200d":"ZWJ"}
    if ch in controls:
        return controls[ch]
    if cls in OPEN | {"PDI", "LRE", "RLE", "PDF", "LRO", "RLO"}:
        return cls
    if 33 <= ord(ch) <= 126:
        return ch
    return f"U+{ord(ch):04X}"


def build(text, base="auto", cuts=()):
    if not isinstance(text, str) or base not in ("auto", "ltr", "rtl"):
        raise ValueError("expected Unicode text and base auto/ltr/rtl")
    if any(0xD800 <= ord(c) <= 0xDFFF for c in text):
        raise ValueError("surrogates are not Unicode scalar values")
    if list(cuts) != sorted(set(cuts)) or any(type(c) is not int or not 0 < c < len(text) for c in cuts):
        raise ValueError("breaks must be strictly increasing interior scalar boundaries")
    if any(text[c-1:c+1] == "\r\n" for c in cuts):
        raise ValueError("a break cannot split CRLF")
    chars, lines, paragraphs = [], [], []
    cutset = set(cuts)
    u16 = byte = 0
    eng = engine()
    for p, (a, b) in enumerate(paragraph_spans(text)):
        para_base, classes, raw = eng.paragraph(text[a:b], base)
        spans, orphan = isolations(classes, a, b)
        paragraphs.append(dict(start=a, end=b, base_level=para_base, isolates=spans, orphan_pdi=orphan))
        stops = [j for j in range(a+1, b) if j in cutset or text[j-1] == "\u2028"] + [b]
        if b > a and text[b-1] == "\u2028":
            stops.append(b)  # Preserve an empty physical line after a final LS.
        start = a
        for end in stops:
            sub = slice(start-a, end-a)
            levels, order = arrange(classes[sub], raw[sub], para_base)
            backward = [start + j for j in order]
            forward = [None] * (end-start)
            for v, l in enumerate(order):
                forward[l] = v
            line = len(lines)
            lines.append(dict(paragraph=p, start=start, end=end, logical_to_visual=forward,
                              visual_to_logical=backward))
            for i in range(start, end):
                ch, cls = text[i], classes[i-a]
                label = token(ch, cls)
                size, units = len(ch.encode("utf-8")), 1 + (ord(ch) > 65535)
                chars.append(dict(logical=i, code=f"U+{ord(ch):04X}", token=label, bidi=cls,
                                  utf8=[byte, byte+size], utf16=[u16, u16+units], line=line,
                                  visual=forward[i-start], x9_removed=cls in X9,
                                  bidi_control=ord(ch) in (0x061c, 0x200e, 0x200f) or cls in (OPEN | {"PDI", "LRE", "RLE", "LRO", "RLO", "PDF"}),
                                  paragraph_level=None if cls in X9 else raw[i-a],
                                  line_level=levels[i-start]))
                byte += size
                u16 += units
            start = end
    return dict(schema="bidi-run-sheet/1", unicode=UCD, engine=eng.version,
                input=dict(text=text, base=base, breaks=list(cuts)),
                paragraphs=paragraphs, lines=lines, chars=chars)
