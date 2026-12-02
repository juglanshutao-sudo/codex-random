"""Print an independent inventory using Debian and GNU readers."""
from hashlib import sha256
from pathlib import Path
import subprocess


def out(*args, **kwargs):
    return subprocess.check_output(args, **kwargs)


if __name__ == "__main__":
    print(out("dpkg-deb", "--version").splitlines()[0].decode())
    print(out("ar", "--version").splitlines()[0].decode())
    print(out("tar", "--version").splitlines()[0].decode())
    print(out("zstd", "--version").decode().strip())
    for file in ("examples/left.deb", "examples/right.deb"):
        print(file, sha256(Path(file).read_bytes()).hexdigest())
        for option in ("--ctrl-tarfile", "--fsys-tarfile"):
            raw = out("dpkg-deb", option, file)
            print(option, len(raw), sha256(raw).hexdigest())
        print(out("dpkg-deb", "-c", file).decode(), end="")
        print("md5sums declaration:", out("dpkg-deb", "-I", file, "md5sums").decode().strip())
        content = out("tar", "-xOf", "-", "./usr/share/lantern/message", input=raw)
        print("GNU md5sum on dpkg-decoded message:", out("md5sum", input=content).decode().strip())
