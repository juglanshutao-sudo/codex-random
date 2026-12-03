"""Disk-assisted NFC byte writer for unbounded, canonically ordered mark runs."""
from contextlib import ExitStack
from struct import Struct
from tempfile import TemporaryFile

from nfc import tables

WORD = Struct("<I")
IO_BYTES = 32768


class MarkRuns:
    """Stable FIFO for each nonzero CCC. A segment crosses the threshold at most once."""
    def __init__(self, limit, tempdir):
        self.limit = limit
        self.tempdir = tempdir
        self.buckets = {}
        self.files = None
        self.count = 0
        self.spills = self.disk_bytes = self.max_in_memory = 0

    def _file(self):
        return self.files.enter_context(TemporaryFile(mode="w+b", dir=self.tempdir))

    def add(self, ccc, cp):
        if self.count == self.limit and self.files is None:
            self.files = ExitStack()
            for key, values in self.buckets.items():
                f = self._file()
                for value in values:
                    f.write(WORD.pack(value))
                self.buckets[key] = f
            self.spills += 1
            self.disk_bytes += self.count * WORD.size
        if self.files is None:
            self.buckets.setdefault(ccc, []).append(cp)
            self.max_in_memory = max(self.max_in_memory, self.count + 1)
        else:
            if ccc not in self.buckets:
                self.buckets[ccc] = self._file()
            self.buckets[ccc].write(WORD.pack(cp))
            self.disk_bytes += WORD.size
        self.count += 1

    def values(self, ccc, skip=0):
        bucket = self.buckets[ccc]
        if self.files is None:
            for i in range(skip, len(bucket)):
                yield bucket[i]
        else:
            bucket.seek(skip * WORD.size)
            while block := bucket.read(IO_BYTES):
                for (cp,) in WORD.iter_unpack(block):
                    yield cp

    def clear(self):
        if self.files is not None:
            self.files.close()
            self.files = None
        self.buckets.clear()
        self.count = 0


class SpillNFCWriter:
    """Stream NFC to a binary sink. The context manager cleans up on early exit."""
    def __init__(self, sink, limit, tempdir=None):
        if type(limit) is not int or limit < 0:
            raise ValueError("--spill-after must be a nonnegative integer")
        self.db = tables()
        self.runs = MarkRuns(limit, tempdir)
        self.sink = sink
        self.pending_bytes = bytearray()
        self.starter = None
        self.closed = False
        self.peak_pending = 0
        self.offset = 0

    def _emit(self, cp):
        self.pending_bytes.extend(chr(cp).encode("utf8"))
        if len(self.pending_bytes) >= IO_BYTES:
            self._write()

    def _write(self):
        if not self.pending_bytes:
            return
        output = memoryview(bytes(self.pending_bytes))
        self.pending_bytes.clear()
        while output:
            written = self.sink.write(output)
            if written is None or not 0 < written <= len(output):
                raise OSError("output sink did not make progress")
            output = output[written:]

    def _boundary(self, incoming):
        starter = self.starter
        classes = sorted(self.runs.buckets)
        consumed = {}
        remaining = self.runs.count
        # Within a class, the first retained mark blocks every later mark of that
        # class. A higher class can resume composition. No output array is needed.
        if starter is not None:
            for ccc in classes:
                n = 0
                for mark in self.runs.values(ccc):
                    mixed = self.db.pair(starter, mark)
                    if mixed is None:
                        break
                    n += 1
                    starter = mixed
                consumed[ccc] = n
                remaining -= n
        if starter is not None and remaining == 0 and incoming is not None:
            joint = self.db.pair(starter, incoming)
            if joint is not None:
                self.runs.clear()
                self.starter = joint
                return
        if starter is not None:
            self._emit(starter)
        for ccc in classes:
            for mark in self.runs.values(ccc, consumed.get(ccc, 0)):
                self._emit(mark)
        self.runs.clear()
        self.starter = incoming

    def _accept(self, cp):
        mapping = self.db.mapping(cp)
        if mapping:
            for child in mapping:
                self._accept(child)
            return
        ccc = self.db.ccc.get(cp)
        if ccc is None:
            self._boundary(cp)
        else:
            self.runs.add(ccc, cp)
        self.peak_pending = max(self.peak_pending, self.runs.count + (self.starter is not None))

    def feed(self, text):
        if self.closed:
            raise ValueError("feed after finish")
        if not isinstance(text, str):
            raise TypeError("feed expects str")
        for i, char in enumerate(text):
            if 0xD800 <= ord(char) <= 0xDFFF:
                raise ValueError(f"surrogate at scalar offset {self.offset + i}")
        try:
            for char in text:
                self._accept(ord(char))
            self._write()
        except BaseException:
            self.close()
            raise
        self.offset += len(text)

    def finish(self):
        if not self.closed:
            try:
                self._boundary(None)
                self._write()
            finally:
                self.close()

    def close(self):
        self.runs.clear()
        self.pending_bytes.clear()
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
