"""Stream LF counts, UTF-8 validation and a bounded excerpt in one pass."""
import codecs

MAX_EXCERPT_BYTES = 1024 * 1024
MAX_EXCERPT_LINES = 4096


def after_breaks(chunk, count):
    offset = 0
    for _ in range(count):
        offset = chunk.index(b"\n", offset) + 1
    return offset


class LineExcerpt:
    def __init__(self, bounds):
        self.start, self.end = bounds
        self.breaks = 0
        self.partial_line = False
        self.decoder = codecs.getincrementaldecoder("utf-8")()
        self.nul = False
        self.excerpt = bytearray()
        self.selected_bytes = 0

    def feed(self, chunk):
        if not chunk:
            return
        if self.decoder is not None:
            try:
                self.decoder.decode(chunk)
            except UnicodeDecodeError:
                self.decoder = None
        self.nul |= b"\0" in chunk
        first = self.breaks + 1
        breaks_here = chunk.count(b"\n")
        self.breaks += breaks_here
        self.partial_line = not chunk.endswith(b"\n")

        # Almost all chunks of a large file are outside a small citation.
        # Only locate individual separators where the requested span intersects.
        if first > self.end or self.breaks + 1 < self.start:
            return
        begin = after_breaks(chunk, max(0, self.start - first))
        stop = len(chunk)
        if self.end <= self.breaks:
            stop = after_breaks(chunk, self.end - first + 1)
        self.selected_bytes += stop - begin
        if self.selected_bytes <= MAX_EXCERPT_BYTES and self.end - self.start < MAX_EXCERPT_LINES:
            self.excerpt.extend(chunk[begin:stop])

    def report(self):
        result = {"requested": [self.start, self.end], "excerpt": []}
        if self.decoder is not None:
            try:
                self.decoder.decode(b"", final=True)
            except UnicodeDecodeError:
                self.decoder = None
        if self.decoder is None:
            return dict(result, status="non_utf8")
        if self.nul:
            return dict(result, status="binary_nul")
        available = self.breaks + int(self.partial_line)
        result["available"] = available
        if self.end > available:
            return dict(result, status="out_of_bounds")
        if self.selected_bytes > MAX_EXCERPT_BYTES or self.end - self.start >= MAX_EXCERPT_LINES:
            return dict(result, status="excerpt_limit", selected_bytes=self.selected_bytes,
                        limit_bytes=MAX_EXCERPT_BYTES, limit_lines=MAX_EXCERPT_LINES)
        lines = self.excerpt.decode("utf-8").split("\n")
        if lines[-1] == "":
            lines.pop()
        result["excerpt"] = [{"number": n, "text": line} for n, line in enumerate(lines, self.start)]
        return dict(result, status="valid")
