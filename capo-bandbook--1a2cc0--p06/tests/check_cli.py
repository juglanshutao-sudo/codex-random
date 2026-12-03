"""Exercise real files and public commands in an isolated temporary directory."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chordbook import parse


def run(*args, good=True):
    proc = subprocess.run([sys.executable, "-B", str(ROOT/"bandbook.py"), *map(str,args)],
                          capture_output=True, text=True)
    assert (proc.returncode == 0) == good, (args, proc.stdout, proc.stderr)
    return proc


with tempfile.TemporaryDirectory() as td:
    d = Path(td)
    original = d/"source.cho"
    original.write_text("{t: 返场}\n{meta: key C}\n{meta: capo 2}\n{soc: 回声}\n[C/E]春 [G7]天 [C6/9/E] [*stop] [N.C.]\n{eoc}\n")
    source = original.read_bytes()
    run(original, d/"first", "--key", "E♭", "--capo", 3)
    concert = (d/"first/concert.cho").read_text()
    guitar = (d/"first/guitar.cho").read_text()
    assert "[Eb/G]春 [Bb7]天 [Eb6/9/G] [*stop] [N.C.]" in concert
    assert "[C/E]春 [G7]天 [C6/9/E] [*stop] [N.C.]" in guitar
    assert "{soc: 回声}" in concert and "{eoc}" in guitar and original.read_bytes() == source
    print("PASS Unicode, extensions, slash bass, annotations and lyric anchors with original capo 2")
    for name in ("concert", "guitar"):
        result = d/f"again-{name}"
        run(d/f"first/{name}.cho", result, "--capo", 3)
        assert (result/"concert.cho").read_text() == concert
        assert (result/"guitar.cho").read_text() == guitar
    print("PASS both exported files re-import to byte-identical parts")
    run(original, d/"lower", "--transpose", -3, "--capo", 1)
    assert "[B/D#]" in (d/"lower/concert.cho").read_text()
    assert "[Bb/D]" in (d/"lower/guitar.cho").read_text()
    run(original, d/"shape1", "--key", "Eb", "--capo", 1)
    assert "[D/F#]" in (d/"shape1/guitar.cho").read_text()
    print("PASS negative semitones and independent target capo")
    error = run(original,d/"first","--key","C","--capo",0,good=False)
    assert "already exists" in error.stderr
    for broken, reason in [("[Q7]bad","unrecognized"),("[C6/2]bad","unsupported chord"),("[C bad","unmatched"),
                           ("{transpose: 1}","unsupported directive"),("{key: D}","multiple key")]:
        f = d/"invalid.cho"
        f.write_text("{key: C}\n[C]ok\n"+broken+"\n")
        error = run(f,d/"invalid","--capo",0,good=False)
        assert "line 3" in error.stderr and reason in error.stderr and not (d/"invalid").exists()
    print("PASS duplicate destination, invalid inputs, line diagnostics and atomic failure")
    example = ROOT/"samples/swing-low.cho"
    run(example,d/"sample","--key","F","--capo",3)
    assert all((d/"sample"/f.name).read_bytes()==f.read_bytes() for f in (ROOT/"demo/rehearsal").iterdir() if f.is_file())
    print("PASS published sample reproduced byte-for-byte")
