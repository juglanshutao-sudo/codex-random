"""Cross-check declared measurements with dpkg's producer and parser."""
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()


def run(args, cwd=None):
    args = list(map(str, args))
    print("$", " ".join(args))
    proc = subprocess.run(args, cwd=cwd, text=True, capture_output=True)
    print(proc.stdout, proc.stderr, "exit", proc.returncode)
    return proc


def inspect(manifest):
    return run([sys.executable, "-B", project / "triptych.py", manifest])


native = ("my $c=Dpkg::Control->new(); $c->load($ARGV[0]); my $s=Dpkg::Checksums->new();"
          " $s->add_from_string('sha256',$c->{'Checksums-Sha256'}); print qq{accepted\\n};")
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src = project / "examples/clean"
    original = next(src.glob("*.changes"))
    artifact = next(src.glob("*.deb"))
    clean = original.read_text()
    run(["dpkg-genchanges", "--version"])
    fresh = run(["dpkg-genchanges", "-b", "-u" + str(src)], cwd=project / "examples/source")
    assert fresh.stdout.encode() == original.read_bytes()
    for program in ["md5sum", "sha1sum", "sha256sum"]:
        run([program, artifact]).check_returncode()
    inspect(original).check_returncode()
    perl = ["perl", "-MDpkg::Control", "-MDpkg::Checksums", "-e", native]
    run([*perl, original]).check_returncode()
    target = root / original.name
    def make(content):
        target.write_text(content)
        return inspect(target)
    assert make(clean).returncode == 1  # manifest alone, no package yet
    (root / artifact.name).write_bytes(artifact.read_bytes())
    assert make(clean.replace("836 misc", "835 misc")).returncode == 1
    assert make(clean + "\nSource: unexpected-second-stanza\n").returncode == 2
    (root / "a").write_bytes(artifact.read_bytes())
    one = clean.replace(artifact.name, "a").replace("misc optional a", "byhand - a")
    print("single-character artifact")
    make(one)
    run([*perl, target])
    print("only malformed row cites a second existing file")
    (root / "ticket.txt").write_text("1234")
    make(clean.replace("Checksums-Sha256:\n", "Checksums-Sha256:\n bad 4 ticket.txt\n"))
