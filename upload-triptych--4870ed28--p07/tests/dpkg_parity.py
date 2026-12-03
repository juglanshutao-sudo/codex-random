"""Run explicit parity cases against dpkg's parser and the public CLI."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

BASE = Path(__file__).resolve().parents[1]
SAMPLE = next((BASE / "examples/clean").glob("*.changes"))
DEB = next(SAMPLE.parent.glob("*.deb"))
NATIVE = (
    "my $c=Dpkg::Control->new(); $c->load($ARGV[0]); "
    "my $s=Dpkg::Checksums->new(); $s->add_from_string('sha256',$c->{'Checksums-Sha256'});"
)
clean = SAMPLE.read_text()
sha256 = clean.split("Checksums-Sha256:\n")[1].split()[0]
print(subprocess.check_output(["dpkg-query", "-W", "libdpkg-perl"], text=True).strip())
cases = [
    ("unchanged", DEB.name, clean, True),
    ("one-char", "a", clean.replace(DEB.name, "a"), False),
    ("two-chars", "ab", clean.replace(DEB.name, "ab"), True),
    ("punctuation", "a-+:.,=09_X~", clean.replace(DEB.name, "a-+:.,=09_X~"), True),
    ("uppercase-hex", DEB.name, clean.replace(sha256, sha256.upper()), False),
    ("malformed-digest", DEB.name, clean.replace(sha256, "bad"), False),
]
with TemporaryDirectory() as folder:
    root = Path(folder)
    manifest = root / "test.changes"
    for label, name, content, expected in cases:
        manifest.write_text(content)
        (root / name).write_bytes(DEB.read_bytes())
        native = subprocess.run(["perl", "-MDpkg::Control", "-MDpkg::Checksums",
                                 "-e", NATIVE, str(manifest)], capture_output=True)
        tool = subprocess.run([sys.executable, str(BASE / "triptych.py"), str(manifest)],
                              capture_output=True)
        print(f"{label:18s} dpkg={native.returncode} triptych={tool.returncode}")
        if (native.returncode == 0) != expected or tool.returncode != (0 if expected else 1):
            raise SystemExit("unexpected parser disagreement")
