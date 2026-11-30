"""Bundle the studio into one HTML file using only the Python standard library."""

import re
import zipfile
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parent


class Bundle(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.source = source
        self.line_offsets = [0] + [m.end() for m in re.finditer("\n", source)]
        self.edits = []
        self.deferred = []
        self.script = None

    def source_offset(self):
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "script" and attrs.get("src"):
            self.script = self.source_offset(), attrs["src"], "defer" in attrs
        elif tag == "link" and "stylesheet" in attrs.get("rel", "").lower().split():
            css = (ROOT / attrs["href"]).read_text(encoding="utf-8")
            css = re.sub(r"<(/style)", r"<\\\1", css, flags=re.IGNORECASE)
            start = self.source_offset()
            end = start + len(self.get_starttag_text())
            self.edits.append((start, end, f"<style>\n{css}\n</style>"))

    def handle_endtag(self, tag):
        if tag == "script" and self.script:
            start, path, deferred = self.script
            self.script = None
            js = (ROOT / path).read_text(encoding="utf-8")
            js = re.sub(r"<(/script)", r"<\\\1", js, flags=re.IGNORECASE)
            inline = f"<script>\n{js}\n</script>"
            end = self.source.index(">", self.source_offset()) + 1
            if deferred:
                self.deferred.append(inline)
                inline = ""
            self.edits.append((start, end, inline))
        elif tag == "body" and self.deferred:
            start = self.source_offset()
            self.edits.append((start, start, "\n".join(self.deferred) + "\n"))
            self.deferred.clear()

    def render(self):
        self.feed(self.source)
        self.close()
        parts = []
        cursor = 0
        for start, end, replacement in self.edits:
            parts.extend((self.source[cursor:start], replacement))
            cursor = end
        parts.extend((self.source[cursor:], *self.deferred))
        return "".join(parts)


if __name__ == "__main__":
    source = (ROOT / "index.html").read_text(encoding="utf-8")
    html = Bundle(source).render()
    output = ROOT / "dist" / "Overprint-Studio.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(html, encoding="utf-8")
    archive = output.with_suffix(".zip")
    # Fixed ZIP metadata keeps the downloadable edition reproducible.
    entry = zipfile.ZipInfo(output.name, date_time=(2026, 1, 1, 0, 0, 0))
    entry.compress_type = zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr(entry, output.read_bytes())
    print(output, archive, sep="\n")
