"""Replay boundary inputs, verify the word ledger and check the *printed* lines."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(program, directory):
    return subprocess.run([sys.executable, str(ROOT / program), "--source", str(directory)],
                          capture_output=True, text=True, check=False)


def check_ledger(directory, report):
    voices = "aeiou"
    manuscripts = {v: (ROOT / directory / (v + ".txt")).read_text(encoding="utf-8") for v in voices}
    with (ROOT / "edition" / report).open(encoding="utf-8", newline="") as stream:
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
    print(f"{report}: all {len(ledger)} tokens match their inclusive source columns.")
    return manuscripts


def main():
    voices = "aeiou"
    manuscripts = check_ledger("poems", "words.tsv")
    coda = check_ledger("coda", "coda-words.tsv")
    for directory in ("poems", "coda"):
        for program in ("audit.py", "check_letters.py"):
            result = run(program, ROOT/directory)
            assert result.returncode == 0, (program, directory, result.stderr)
        print(f"{directory}: both spelling audits pass.")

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
    assert len(book)==12 and len(book.get_toc())==12
    for i,v in enumerate(voices,1):
        page=book[i]
        lines=page.get_text(clip=fitz.Rect(31,130,390,542)).splitlines()
        expected=[s for s in manuscripts[v].splitlines() if s]
        assert lines==expected, (v,lines,expected)
        print(f"PDF page {i+1}: {len(lines)} printed lines match {v}.txt exactly.")
    score = json.loads((ROOT/"reading-score.json").read_text(encoding="utf-8"))
    for page_no, scene in enumerate(score,7):
        page = book[page_no-1]
        links = sorted(page.get_links(), key=lambda item: item["from"].y0)
        assert len(links) == len(scene["excerpts"]) == 5
        printed = page.get_text(clip=fitz.Rect(96,157,399,458)).splitlines()
        expected = []
        for link,(v,first,last) in zip(links, scene["excerpts"]):
            source = manuscripts[v.lower()].splitlines()
            expected.extend(source[first-1:last])
            assert link["kind"]==fitz.LINK_GOTO and link["page"] == voices.index(v.lower())+1
            # Hit a visible excerpt and read the exact line at its destination.
            positions = page.search_for(source[first-1])
            assert any(link["from"].contains((box.tl+box.br)/2) for box in positions)
            at = link["to"].y
            dest = book[link["page"]]
            target_lines = [
                "".join(span["text"] for span in line["spans"])
                for block in dest.get_text("dict")["blocks"] if "lines" in block
                for line in block["lines"]
                if 22 < line["spans"][0]["origin"][1] - at < 36
            ]
            assert target_lines == [source[first-1]], (v, first, target_lines)
        assert printed == expected, scene["title"]
        print(f"PDF page {page_no}: {len(printed)} excerpt lines match; five clickable excerpts land on their exact source lines.")
    ending = book[9].get_text(clip=fitz.Rect(77,140,385,521)).splitlines()
    assert ending == [row for v in voices for row in coda[v].splitlines()]
    print("PDF page 10: ten coda lines match the five source couplets.")
    font_refs = {f[0] for p in book for f in p.get_fonts()}
    assert len(font_refs)==5 and all(book.extract_font(ref)[3] for ref in font_refs)
    print("PDF: all five font resources embedded.")
    for i in (10,11):
        blocks=[b for b in book[i].get_text("blocks") if b[1]>115 and b[1]<545]
        assert all(b[3]<546 for b in blocks), blocks
    print("PDF: all 12 pages and bookmarks present; notes above footer.")


if __name__=="__main__":
    main()
