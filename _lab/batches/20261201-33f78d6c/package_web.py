"""Make small, reproducible offline ZIPs of the interactive projects in this batch."""
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parents[3]
PROJECTS = (
    "fault-garden--33f78d6c--p09",
    "bridgecut-studio--33f78d6c--p10",
    "shadow-quorum--33f78d6c--p14",
)


class Dependencies(HTMLParser):
    def __init__(self):
        super().__init__()
        self.files = {"index.html"}

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag in {"img", "script", "source"}:
            ref = attrs.get("src")
        elif tag == "link" and attrs.get("rel") in {"stylesheet", "icon"}:
            ref = attrs.get("href")
        else:
            return
        if not ref or ref.startswith("data:"):
            return
        path = PurePosixPath(ref)
        if ":" in ref or path.is_absolute() or ".." in path.parts:
            raise ValueError(f"External dependency: {ref}")
        self.files.add(str(path))


def package(name):
    project = ROOT / name
    deps = Dependencies()
    deps.feed((project / "index.html").read_text())
    paths = sorted(deps.files)
    examples = project / "examples"
    if examples.is_dir():
        paths.extend(str(p.relative_to(project)) for p in sorted(examples.rglob("*")) if p.is_file())
    with ZipFile(project / "offline.zip", "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in paths:
            info = ZipInfo(relative, (2026, 12, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (project / relative).read_bytes())
    with ZipFile(project / "offline.zip") as archive:
        assert archive.testzip() is None
    print(f"{name}: {len(paths)} files")


if __name__ == "__main__":
    for project in PROJECTS:
        package(project)
