"""V0: controlled compressed-member replacement, verified by independent dpkg output."""
import gzip
from hashlib import sha256
from pathlib import Path
import subprocess
import tempfile

example = Path(__file__).resolve().parents[1] / "examples" / "left.deb"
with tempfile.TemporaryDirectory(prefix="p14-deb-probe-") as tmp:
    tmp = Path(tmp)
    a = tmp / "a.deb"
    b = tmp / "b.deb"
    a.write_bytes(example.read_bytes())
    decoded = subprocess.check_output(["dpkg-deb", "--fsys-tarfile", a])
    for name in ("debian-binary", "control.tar.gz"):
        (tmp / name).write_bytes(subprocess.check_output(["ar", "p", a, name]))
    (tmp / "data.tar.gz").write_bytes(gzip.compress(decoded, compresslevel=9, mtime=0))
    subprocess.run(["ar", "rcD", "b.deb", "debian-binary", "control.tar.gz", "data.tar.gz"], cwd=tmp, check=True)
    decoded_b = subprocess.check_output(["dpkg-deb", "--fsys-tarfile", b])
    print("source:", example.name)
    digests = []
    for item in (a, b):
        compressed = subprocess.check_output(["ar", "p", item, "data.tar.gz"])
        digests.append(sha256(compressed).hexdigest())
        print(item.name, "compressed data SHA256", digests[-1])
    assert digests[0] != digests[1] and decoded == decoded_b
    print("dpkg-deb decoded SHA256, both:", sha256(decoded).hexdigest())
    print("PASS: data compression differs; decoded tar bytes identical.")
