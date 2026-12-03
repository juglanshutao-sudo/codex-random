"""Read real exported files, including a six-slot A4 page and a dense legal input."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import json
from verify import run, read_paper


def bounds(path):
    root = ET.parse(path).getroot()
    cells = root.findall(".//{*}rect[@data-zone='answer']")
    boxes = set()
    for cell in cells:
        x, y, w, h = (int(cell.get(key)) for key in ("x", "y", "width", "height"))
        assert 52 <= x and x+w <= 742 and h == 35
        boxes.add((y, y+h))
    rows = sorted(boxes)
    assert len(rows) == 6 and all(b+5 <= c for (_, b), (c, _) in zip(rows, rows[1:]))
    footer = int(root.findall(".//{*}line")[-1].get("y1"))
    gap = footer-rows[-1][1]
    assert gap >= 28, (rows, footer)
    return {"answer_rows":rows, "footer":footer, "clearance":gap}


def main():
    doc=json.loads(Path("examples/workshop.json").read_text())
    with TemporaryDirectory() as temp:
        base=Path(temp)
        results = {}
        for name in ("workshop", "dense"):
            if name == "dense":
                # A legal five-line quote, six two-line clues, repeated letters,
                # and a longest-allowed title test the corners of the A4 layout.
                words=["A","B"*12,"C"*12,"D","E"*12,"F"*12]
                doc.update(title="W"*36, signature="ABCDEF", locks={},
                           quote=" ".join([words[0],words[1]+words[2],words[3],words[4]+words[5],"A"]),
                           bank={w:"W"*64 for w in words})
                # Move the terminal A from the quote into one of the answers.
                doc["bank"][words[-1]+"A"]=doc["bank"].pop(words[-1])
            src=base/(name+".json")
            src.write_text(json.dumps(doc))
            run("make",src,base/name)
            proof=read_paper(base/name)
            results[name]={"proof":proof}
            for file in ("worksheet.svg","answer.svg"):
                results[name][file]=bounds(base/name/file)
            run("export",base/name/"edition.json",base/(name+"-reopened"))
            for file in (base/name).iterdir():
                assert file.read_bytes()==(base/(name+"-reopened")/file.name).read_bytes()
        print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
