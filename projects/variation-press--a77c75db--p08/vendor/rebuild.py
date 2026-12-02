"""Rebuild the importable source archive from the verified PyPI source tarball."""
import hashlib
from pathlib import Path
import sys
import tarfile
import zipfile

DIGEST = "a8b43e5678fdb3000695bdaa573117ad683761e5ca38e591c4826eba6d25bb39"
package = Path(sys.argv[1])
if hashlib.sha256(package.read_bytes()).hexdigest() != DIGEST:
    sys.exit("Unexpected source archive SHA-256")
folder = Path(__file__).resolve().parent
with tarfile.open(package) as src, zipfile.ZipFile(folder / "chess-1.11.2.zip", "w") as dest:
    for member in sorted(src, key=lambda m: m.name):
        prefix, _, relative = member.name.partition("/")
        if prefix != "chess-1.11.2" or not member.isfile():
            continue
        if relative == "LICENSE.txt":
            (folder / "COPYING").write_bytes(src.extractfile(member).read())
        if relative.startswith("chess/") and relative.endswith((".py", "py.typed")):
            info = zipfile.ZipInfo(relative)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            dest.writestr(info, src.extractfile(member).read())
