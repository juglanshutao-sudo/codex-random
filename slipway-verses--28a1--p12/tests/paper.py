from pathlib import Path
import itertools, json
import fitz

ROOT = Path(__file__).resolve().parents[1]
MM = 72 / 25.4
corpus = json.loads((ROOT/"corpus.json").read_text())
pdf = fitz.open(ROOT/"samples/cut-leaves.pdf")
assert len(pdf) == 4
mat = []
def near(a,b):
    assert abs(a-b)<.01, (a,b)
for leaf,page in enumerate(pdf):
    near(page.rect.width/MM,210); near(page.rect.height/MM,297)
    drawings = page.get_drawings()
    cuts = [path for path in drawings if path["dashes"]!="[] 0"]
    assert len(cuts)==5
    for r,path in enumerate(cuts,1):
        op,a,b=path["items"][0]
        assert op=="l"
        for actual,expected in zip([a.x,a.y,b.x,b.y], [24,49.5*r,210,49.5*r]): near(actual/MM,expected)
    assert any(abs(shape["rect"].width/MM-50)<.01 and shape["rect"].height==0 for shape in drawings)
    seen=[]
    for row in range(6):
        rect=fitz.Rect(26*MM,(row*49.5+22)*MM,173*MM,(row*49.5+34)*MM)
        line=page.get_textbox(rect).strip()
        assert line==corpus["leaves"][leaf]["lines"][row], (line,row,leaf)
        right=fitz.Rect(175*MM,(row*49.5+22)*MM,200*MM,(row*49.5+34)*MM)
        assert page.get_textbox(right).strip()==f"第 {leaf+1} 叶"
        seen.append(line)
    mat.append(seen)
assert len({tuple(mat[x][i] for i,x in enumerate(digits)) for digits in itertools.product(range(4),repeat=6)})==4096
print("4 pages at 210 x 297 mm; 20 vector slits from x=24 to x=210 mm; 4 calibration bars at 50 mm")
print("24 PDF text regions and 24 leaf labels match source; 4096 distinct recoverable print bodies")
