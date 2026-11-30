"""Build selvedge.html from the editable project with Python 3."""

import base64
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
CSS_URL = re.compile(r"""url\(\s*(?P<q>["']?)(?P<url>[^)'"\s]+)(?P=q)\s*\)""", re.I)


def local_file(parent, url):
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or parts.query or parts.fragment or url.startswith("/"):
        raise ValueError(f"Expected a relative project asset, found {url!r}")
    path = (parent / parts.path).resolve()
    path.relative_to(ROOT)
    if not path.is_file():
        raise FileNotFoundError(f"Missing project asset: {path}")
    return path


def svg_uri(path):
    if path.suffix.lower() != ".svg":
        raise ValueError(f"Expected an SVG asset, found {path}")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return "data:image/svg+xml;base64," + encoded


def inline_css(path):
    def replace_url(match):
        url = match["url"]
        if url.startswith(("#", "data:")):
            return match[0]
        return 'url("' + svg_uri(local_file(path.parent, url)) + '")'

    css = path.read_text(encoding="utf-8")
    if re.search(r"@import\b|</style\b", css, re.I):
        raise ValueError(f"Unsupported import or closing style tag in {path}")
    return CSS_URL.sub(replace_url, css)


class Page(HTMLParser):
    """Replace just resource tags. Preserve SVG symbols and all other markup verbatim."""

    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.line_starts = [0] + [m.end() for m in re.finditer("\n", source)]
        self.edits = []
        self.scripts = []
        self.body_end = None

    def source_position(self):
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        start = self.source_position()
        end = start + len(self.get_starttag_text())
        if tag == "script" and "src" in attrs:
            if set(attrs) != {"src", "defer"}:
                raise ValueError("Expected a classic, deferred script")
            closing = re.match(r"\s*</script\s*>", self.source[end:], re.I)
            if not closing:
                raise ValueError("External script tag must have an empty body")
            path = local_file(ROOT, attrs["src"])
            code = path.read_bytes().decode("utf-8")
            if re.search(r"</script\b", code, re.I):
                raise ValueError(f"Closing script tag in {path} would break standalone HTML")
            self.scripts.append("<script>\n" + code + "\n</script>\n")
            self.edits.append((start, end + closing.end(), ""))
        elif tag == "link" and attrs.get("rel") == "stylesheet":
            css = inline_css(local_file(ROOT, attrs["href"]))
            self.edits.append((start, end, "<style>\n" + css + "\n</style>"))
        elif tag == "img" or (tag == "link" and attrs.get("rel") == "icon"):
            key = "src" if tag == "img" else "href"
            attrs[key] = svg_uri(local_file(ROOT, attrs[key]))
            fields = [k if v is None else f'{k}="{escape(v, quote=True)}"' for k, v in attrs.items()]
            self.edits.append((start, end, f"<{tag} " + " ".join(fields) + ">"))

    def handle_endtag(self, tag):
        if tag == "body":
            self.body_end = self.source_position()

    def bundle(self):
        self.feed(self.source)
        self.close()
        if self.body_end is None or not self.scripts:
            raise ValueError("Page must contain a body and deferred scripts")
        self.edits.append((self.body_end, self.body_end, "".join(self.scripts)))
        result = self.source
        for start, end, replacement in reversed(sorted(self.edits)):
            result = result[:start] + replacement + result[end:]
        return result


if __name__ == "__main__":
    html = Page((ROOT / "index.html").read_text(encoding="utf-8")).bundle()
    target = ROOT / "selvedge.html"
    target.write_bytes(html.encode("utf-8"))
    print(f"Wrote {target.name} ({target.stat().st_size:,} bytes)")
