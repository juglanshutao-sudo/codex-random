"""Compare the historical Pandoc reader fixture with both generated DOCX files."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from revision_twins import export


if __name__ == "__main__":
    source = Path(sys.argv[1])
    digest = sha256(source.read_bytes()).hexdigest()
    assert digest == "d3bce2dba430982438a7ac2a551c65606395c4e87db79125e2f0b9ccaf09335f", digest
    print("input sha256", digest)
    with TemporaryDirectory() as tmp:
        delivery = Path(tmp) / "delivery"
        assert export(source, delivery) == 1
        for mode in ("accept", "reject"):
            expected = subprocess.check_output(["pandoc", "--track-changes=" + mode, str(source), "-t", "plain"]).decode().strip()
            actual = Document(delivery / (mode + "ed.docx")).paragraphs[0].text
            assert expected == actual, (expected, actual)
            print(mode, actual)
