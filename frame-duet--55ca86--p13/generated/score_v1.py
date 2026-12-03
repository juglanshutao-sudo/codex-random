"""Frame Duet portable runtime. Generated modules append a schema-specific IR."""
import re


class WireError(ValueError):
    def __init__(self, code, path, offset, detail, spans=()):
        super().__init__(f"{code} at {path} (byte {offset}): {detail}")
        self.diagnostic = dict(code=code, path=path, offset=offset, detail=detail, spans=list(spans))
        self.completed = []


class Decoder:
    """A generator stack holds scope, array index and field start across feed calls."""
    def __init__(self, ir):
        self.ir = ir
        self.offset = 0
        self.closed = False
        self.part = bytearray()
        self._start()

    def _start(self):
        self.start = self.offset
        self.spans = []
        self.reader = self._block(self.ir, "$")
        self.pending = next(self.reader)

    def _error(self, code, path, offset, detail):
        return WireError(code, path, offset, detail, self.spans)

    def _read(self, n, path):
        if n:
            return (yield n, path)
        return b""

    def _block(self, fields, parent):
        value = {}
        for op, name, *args in fields:
            path = parent + "." + name
            start = self.offset
            if op == "int":
                width, order, lo, hi = args
                raw = yield from self._read(width, path)
                v = int.from_bytes(raw, order)
                if not lo <= v <= hi:
                    raise self._error("range", path, start, f"{v} outside [{lo},{hi}]")
            elif op in ("bytes", "array"):
                dim, limit = args[:2]
                n = value[dim] if isinstance(dim, str) else dim
                if n > limit:
                    raise self._error("limit", path, start, f"dimension {n} exceeds {limit}")
                if op == "bytes":
                    raw = yield from self._read(n, path)
                    v = raw.hex()
                else:
                    v = []
                    for i in range(n):
                        v.append((yield from self._block(args[2], f"{path}[{i}]")))
            else:
                tag, branches = args
                k = value[tag]
                if k not in branches:
                    raise self._error("unknown-tag", path, start, f"{tag}={k}")
                v = yield from self._block(branches[k], path)
            value[name] = v
            self.spans.append(dict(path=path, start=start, end=self.offset))
        return value

    def _iter_chunk(self, chunk):
        if self.closed:
            raise ValueError("decoder closed")
        data = memoryview(chunk).cast("B")
        cursor = 0
        try:
            while cursor < len(data):
                width, _ = self.pending
                n = min(width - len(self.part), len(data) - cursor)
                self.part.extend(data[cursor:cursor + n])
                cursor += n
                self.offset += n
                if len(self.part) != width:
                    continue
                raw = bytes(self.part)
                self.part.clear()
                try:
                    self.pending = self.reader.send(raw)
                except StopIteration as done:
                    frame = dict(start=self.start, end=self.offset,
                                 value=done.value, spans=self.spans)
                    self._start()
                    yield frame
        except WireError:
            self.closed = True
            raise

    def feed(self, chunk):
        frames = []
        try:
            frames.extend(self._iter_chunk(chunk))
        except WireError as error:
            error.completed = frames
            raise
        return frames

    def finish(self):
        if self.closed:
            raise ValueError("decoder closed")
        self.closed = True
        if self.start != self.offset:
            n, path = self.pending
            raise self._error("truncated", path, self.offset, f"missing {n - len(self.part)} field byte(s)")


def iter_stream(ir, source, chunk_size=4096):
    """Read one available block at a time and yield each completed frame immediately."""
    if type(chunk_size) is not int or not 1 <= chunk_size <= 1048576:
        raise ValueError("chunk must be 1..1048576")
    reader = getattr(source, "read1", source.read)
    decoder = Decoder(ir)
    while chunk := reader(chunk_size):
        yield from decoder._iter_chunk(chunk)
    decoder.finish()


def _bad(path, reason):
    raise ValueError(f"{path}: {reason}")


def _blob(value, path):
    if not isinstance(value, str) or len(value) % 2 or not re.fullmatch(r"[0-9A-Fa-f]*", value):
        _bad(path, "expected contiguous pairs of hexadecimal digits")
    return bytes.fromhex(value)


def _prepare(fields, obj, parent):
    """Measure and validate the entire tree before joining byte segments."""
    if not isinstance(obj, dict):
        _bad(parent, "expected object")
    extra = set(obj) - {f[1] for f in fields}
    if extra:
        _bad(parent, f"unknown fields {sorted(extra)}")
    derived = {}
    prepared = {}
    for op, name, *args in fields:
        if op not in ("array", "bytes"):
            continue
        path = f"{parent}.{name}"
        val = obj.get(name)
        dim, limit = args[:2]
        if op == "bytes":
            if isinstance(val, str) and len(val) > 2 * limit:
                _bad(path, f"byte length exceeds {limit}")
            val = _blob(val, path)
        elif not isinstance(val, list):
            _bad(path, "expected array")
        count = len(val)
        if count > limit or isinstance(dim, int) and count != dim:
            _bad(path, f"dimension {count} violates {dim!r}, limit {limit}")
        prepared[name] = val
        if isinstance(dim, str):
            derived[dim] = count

    result = []
    selectors = {}
    for op, name, *args in fields:
        path = f"{parent}.{name}"
        if op == "int":
            width, order, lo, hi = args
            v = derived.get(name, obj.get(name))
            if type(v) is not int or not lo <= v <= hi:
                _bad(path, f"expected integer in [{lo},{hi}]")
            selectors[name] = v
            result.append(v.to_bytes(width, order))
        elif op == "bytes":
            result.append(prepared[name])
        elif op == "array":
            for i, obj_item in enumerate(prepared[name]):
                result.extend(_prepare(args[2], obj_item, f"{path}[{i}]"))
        else:
            k = selectors[args[0]]
            if k not in args[1]:
                _bad(path, f"unknown {args[0]}={k}")
            result.extend(_prepare(args[1][k], obj.get(name), path))
    return result


def encode_record(ir, value):
    return b"".join(_prepare(ir, value, "$"))

IR = (('int', 'kind', 1, 'big', 0, 255), ('switch', 'body', 'kind', {0: (), 1: (('int', 'size', 1, 'big', 0, 255), ('bytes', 'title', 'size', 48)), 2: (('int', 'count', 1, 'big', 0, 255), ('array', 'notes', 'count', 32, (('int', 'delta', 2, 'big', 0, 65535), ('int', 'pitch', 1, 'big', 0, 127), ('int', 'velocity', 1, 'big', 0, 127))))}), ('bytes', 'vendor', 1, 1))
BOUNDS = {'min_bytes': 2, 'max_bytes': 131, 'max_work': 133}

def decoder():
    return Decoder(IR)

def encode(value):
    return encode_record(IR, value)
