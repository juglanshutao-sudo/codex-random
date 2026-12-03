"""Export the example and reopen its two files through the receiving workflow."""
from pathlib import Path
import tempfile

from folio import run
from reopen import open_window, inspect

base = Path(__file__).resolve().parent / "examples"
with tempfile.TemporaryDirectory() as work:
    out = Path(work) / "window"
    run(base/"relay.cfg", base/"relay.dat", "-.25", ".75", "recorded", out)
    report, rows = open_window(out)
    inspect(report, rows, None)
