"""Repeat the author's envoi edit from a clean reading copy, using normal CLI commands."""
from pathlib import Path
from subprocess import run
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "examples/last-fare.rw"
EARLIER = """In my hand a paper boat is crossing
a saucer of light among the change.
I ring the bell. He waits for me to slip."""
LATER = """In his hand the bank’s boat makes its first crossing
from booth to tide. It rides so light. Keep the change,
he calls. Beneath the muffled bell it clears the slip."""


def cli(*args):
    return run([sys.executable, "-B", str(ROOT / "returning.py"), *args],
               check=True, capture_output=True, text=True).stdout


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    working, reading, revised = (tmp / s for s in ("first.rw", "reading.txt", "revised.rw"))
    # Recreate the three earlier lines; all other verse is unchanged.
    working.write_text(FINAL.read_text(encoding="utf-8").replace(LATER, EARLIER), encoding="utf-8")
    cli("export", working, reading, "--format", "txt")
    before = reading.read_text(encoding="utf-8")
    assert EARLIER in before
    reading.write_text(before.replace(EARLIER, LATER), encoding="utf-8")
    cli("restore", working, reading, revised)
    print(cli("proof", revised), end="")
    print(cli("collate", working, revised), end="")
    clean = tmp / "final.txt"
    cli("export", revised, clean, "--format", "txt")
    assert clean.read_bytes() == (ROOT / "editions/last-fare.txt").read_bytes()
    print("Restored text and distributed reading edition agree byte for byte.")
