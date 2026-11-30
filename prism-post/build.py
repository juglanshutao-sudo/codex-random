"""Bundle the game's local CSS and classic scripts into a single offline page."""

import argparse
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


class AssetInliner(HTMLParser):
    def __init__(self, source, directory):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.directory = directory
        self.line_starts = [0] + [match.end() for match in re.finditer("\n", source)]
        self.parts = []
        self.cursor = 0

    def handle_starttag(self, tag, attrs):
        properties = dict(attrs)
        if tag == "script":
            target, attribute, suffix = "script", "src", ".js"
        elif tag == "link" and properties.get("rel", "").lower() == "stylesheet":
            target, attribute, suffix = "style", "href", ".css"
        else:
            return

        location = properties.get(attribute) or ""
        if not re.fullmatch(r"\./[^/?#]+" + re.escape(suffix), location):
            return

        content = (self.directory / location).read_text(encoding="utf-8")
        # HTML raw-text elements recognize their end tag even inside quoted code.
        content = re.sub(r"</(?=" + target + r"\b)", r"<\\/", content, flags=re.I)
        retained = []
        for key, value in attrs:
            if key == attribute or (tag == "link" and key == "rel"):
                continue
            retained.append(key if value is None else f'{key}="{escape(value, quote=True)}"')
        opening = " ".join([target, *retained])
        replacement = f"<{opening}>\n{content}\n"
        if tag == "link":
            replacement += "</style>"

        line, column = self.getpos()
        start = self.line_starts[line - 1] + column
        self.parts.extend([self.source[self.cursor:start], replacement])
        self.cursor = start + len(self.get_starttag_text())

    def render(self):
        self.feed(self.source)
        self.close()
        return "".join(self.parts) + self.source[self.cursor:]


def main():
    directory = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=directory / "折光邮局.html")
    parser.add_argument("--zip", action="store_true", help="Also produce a downloadable prism-post.zip alongside the page")
    args = parser.parse_args()
    index = directory / "index.html"
    if args.output.resolve() == index:
        parser.error("Choose an output path separate from index.html")
    package = args.output.with_name("prism-post.zip")
    if args.zip and package.resolve() == args.output.resolve():
        parser.error("Choose an HTML output distinct from the ZIP file")
    page = AssetInliner(index.read_text(encoding="utf-8"), directory).render()
    args.output.write_text(page, encoding="utf-8")
    print(args.output)
    if args.zip:
        entry = ZipInfo("折光邮局.html", date_time=(2026, 1, 1, 0, 0, 0))
        entry.compress_type = ZIP_DEFLATED
        entry.external_attr = 0o644 << 16
        with ZipFile(package, "w") as archive:
            archive.writestr(entry, page.encode("utf-8"))
        print(package)


if __name__ == "__main__":
    main()
