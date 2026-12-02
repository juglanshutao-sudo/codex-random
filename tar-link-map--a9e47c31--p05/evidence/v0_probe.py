"""Observe benign duplicate-name restoration under GNU tar's unlink-first policy."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import tarfile

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    archive = root / "probe.tar"
    with tarfile.open(archive, "w", format=tarfile.USTAR_FORMAT) as output:
        for name, link, payload in [
            ("day", None, b"first"), ("kept", "day", None),
            ("day", None, b"next"), ("copy", "kept", None)
        ]:
            entry = tarfile.TarInfo(name)
            if link:
                entry.type = tarfile.LNKTYPE
                entry.linkname = link
                output.addfile(entry)
            else:
                entry.size = len(payload)
                output.addfile(entry, BytesIO(payload))
    dest = root / "restored"
    dest.mkdir()
    env = dict(os.environ, TAR_OPTIONS="", LC_ALL="C")
    print(subprocess.check_output(["tar", "--version"], text=True).splitlines()[0])
    print("members in order: file(day), kept->day, file(day), copy->kept")
    subprocess.run(["tar", "--unlink-first", "-xf", archive, "-C", dest], env=env, check=True)
    print("day:", (dest/"day").read_bytes().decode())
    print("kept:", (dest/"kept").read_bytes().decode())
    print("copy shares kept inode:", (dest/"copy").samefile(dest/"kept"))
    print("kept shares day inode:", (dest/"kept").samefile(dest/"day"))
    python_dest = root / "python-restored"
    python_dest.mkdir()
    with tarfile.open(archive) as src:
        src.extractall(python_dest, filter="data")  # Only the fixture above.
    print("Python tarfile data filter, same fixture:")
    print("kept:", (python_dest/"kept").read_text())
    print("kept shares day inode:", (python_dest/"kept").samefile(python_dest/"day"))
