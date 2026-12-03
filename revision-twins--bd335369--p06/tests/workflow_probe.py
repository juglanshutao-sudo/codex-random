"""Replay the frozen V1 reviewer's input through independent readers."""
from pathlib import Path
import json
from hashlib import sha256
import subprocess
from tempfile import TemporaryDirectory
import sys
from zipfile import ZipFile

from docx import Document

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from revision_twins import export


def render(documents, work):
    pdf = work / "pdf"
    pdf.mkdir()
    subprocess.run(["soffice", "-env:UserInstallation=" + (work / "profile").as_uri(), "--headless",
                    "--convert-to", "pdf", "--outdir", str(pdf), *map(str, documents)], check=True,
                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return [subprocess.check_output(["pdftotext", "-layout", str(pdf / (d.stem + ".pdf")), "-"],
                                    text=True) for d in documents]


def probe():
    p = BASE / "examples/policy-review.docx"
    digest = sha256(p.read_bytes()).hexdigest()
    print("independent input sha256", digest)
    meta = json.loads((BASE / "project.json").read_text())
    assert (BASE / meta["review"]).is_file()
    assert (BASE / meta["demo"]).is_file()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        delivery = work / "delivery"
        assert export(p, delivery) == 5
        ledger = json.loads((delivery / "changes.json").read_text())
        assert {row["id"] for row in ledger["changes"]} == set(map(str, range(90, 95)))
        files = [delivery / (m + "ed.docx") for m in ("accept", "reject")]
        texts = render(files, work)
        for mode, word, table, header, footer, pdftext, target in zip(
            ("accept", "reject"), (" new ", " old "), ("N\t1\n2", ""), ("", " HEAD "), (" FOOT ", ""), texts, files
        ):
            d = Document(target)
            para = d.paragraphs[0]
            assert para.text == "Policy " + word
            assert para.hyperlinks[0].url == "https://example.org/round" and para.hyperlinks[0].runs[0].bold
            assert d.tables[0].cell(0, 0).tables[0].cell(0, 0).text == table
            assert d.sections[0].header.paragraphs[0].text == header
            assert d.sections[0].footer.paragraphs[0].text == footer
            with ZipFile(p) as src, ZipFile(target) as out:
                for name in src.namelist():
                    if name.endswith(".rels") or name.startswith("word/media/"):
                        assert src.read(name) == out.read(name)
            assert export(target, work / mode) == 0
            fmt = ["pandoc", "-t", "plain"]
            assert subprocess.check_output(fmt + [f"--track-changes={mode}", str(p)]) == subprocess.check_output(fmt + [str(target)])
            normalized = " ".join(pdftext.split())
            assert "Policy " + word.strip() in normalized
            assert ("HEAD" in normalized) == bool(header)
            assert ("FOOT" in normalized) == bool(footer)
            print(mode, "pdf text", repr(normalized))
    print("review and demo links open; IDs 90–94; fonts, external link, tabs, nested table, picture, headers and replay passed")


if __name__ == "__main__":
    probe()
