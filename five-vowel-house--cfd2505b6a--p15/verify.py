"""Replay boundary inputs, verify the word ledger and check the *printed* lines."""
import csv
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(program, directory):
    return subprocess.run([sys.executable, str(ROOT / program), "--source", str(directory)],
                          capture_output=True, text=True, check=False)


def main():
    voices = "aeiou"
    manuscripts = {v: (ROOT / "poems" / (v + ".txt")).read_text(encoding="utf-8") for v in voices}
    with (ROOT / "edition" / "words.tsv").open(encoding="utf-8", newline="") as stream:
        ledger=list(csv.DictReader(stream, delimiter="\t"))
    for v in voices:
        source=manuscripts[v].splitlines()
        rows=[r for r in ledger if r["voice"]==v.upper()]
        for row in rows:
            line=source[int(row["line"])-1]
            token=line[int(row["start_col"])-1:int(row["end_col"])]
            assert token==row["text"] and "".join(c for c in token.lower() if c in voices+"y")==row["vowels_in_order"]
        for n,line in enumerate(source,1):
            group=[r for r in rows if int(r["line"])==n]
            assert [int(r["word"]) for r in group]==list(range(1,len(group)+1))
            letter_stream="".join(c for c in line if c.isalpha() or c=="'")
            assert "".join(r["text"] for r in group)==letter_stream, (v,n)
    print(f"Ledger matches all {len(ledger)} original tokens at their inclusive source columns.")

    cases=[
        ("normal", "u", "THUD! Mum's bus.\r\n", None),
        ("wrong vowel","u","Mum\nMud sprouts thumbs.","2:8"),
        ("hidden Y","a","A Y","1:3"),
        ("Unicode lookalike","a","A mаn","1:4"), # Cyrillic small a
        ("zero vowel","e","Hmpf!","1:1"),
        ("numeric substitution","i","I w1n.","1:4"),
        ("hyphen","o","fog-on","1:4"),
        ("empty","e"," \n","1:1"),
        ("orphan apostrophe","u","Mum'","1:4"),
    ]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for v,src in manuscripts.items(): (tmp/f"{v}.txt").write_text(src, encoding="utf-8")
        for name,v,sample,errpos in cases:
            path=tmp/f"{v}.txt"
            path.write_bytes(sample.encode("utf-8"))
            for script in ("audit.py","check_letters.py"):
                result=run(script,tmp)
                assert result.returncode==(0 if errpos is None else 1), (name,script,result)
                if errpos is not None:
                    assert f"{path}:{errpos} " in result.stderr, (script,name,result.stderr)
            print(f"{name}: both accept" if errpos is None else f"{name}: both reject at {errpos}")
            path.write_text(manuscripts[v],encoding="utf-8")
    import fitz
    book=fitz.open(ROOT/"edition"/"five-windows.pdf")
    assert len(book)==8 and len(book.get_toc())==8
    for i,v in enumerate(voices,1):
        page=book[i]
        lines=page.get_text(clip=fitz.Rect(31,130,390,542)).splitlines()
        expected=[s for s in manuscripts[v].splitlines() if s]
        assert lines==expected, (v,lines,expected)
        print(f"PDF page {i+1}: {len(lines)} printed lines match {v}.txt exactly.")
    for i in (6,7):
        blocks=[b for b in book[i].get_text("blocks") if b[1]>115 and b[1]<545]
        assert all(b[3]<546 for b in blocks), blocks
    print("PDF: all 8 pages and bookmarks present; notes above footer.")


if __name__=="__main__":
    main()
