"""Regenerate and check six called leads without importing the compiler."""
import json
from pathlib import Path
import subprocess as s
from playwright.sync_api import sync_playwright
base = Path(__file__).resolve().parents[1]
args = ["python",str(base/"tower.py"),"6","x16x16x16,12","--title","Turn at the Quay","--bell","3","--leads","6"]
for term in ["2:14","3:1234","5:14","6:1234"]:
    args.extend(["--call",term])
live = json.loads(s.check_output([*args,"--format","json"]))
saved = json.loads((base/"examples/turn-at-the-quay.json").read_text())
assert saved == live
row = "123456"
rows = [row]
pn = ["–"]
perms = {"x":[1,0,3,2,5,4], "16":[0,2,1,4,3,5], "12":[0,1,3,2,5,4],
         "14":[0,2,1,3,5,4], "1234":[0,1,2,3,5,4]}
for ending in ["12","14","1234"]*2:
    for token in ["x","16"]*5+["x",ending]:
        row = "".join(row[j] for j in perms[token])
        rows.append(row)
        pn.append(token)
assert live["rows"] == rows and len(set(rows[:-1])) == 72 and rows[0] == rows[-1]
print("Independent permutation oracle agrees for all 73 rows; closed and true.")
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1240,"height":900})
    html = (base/"editions/turn-at-the-quay.html").read_text()
    assert html == s.check_output([*args,"--format","html"],text=True)
    page.set_content(html)
    assert page.locator("svg").count() == 6
    for lead, svg in enumerate(page.locator("svg").all()):
        right_column = svg.locator("text.meta").all_text_contents()[1::2]
        assert right_column == pn[12*lead:12*lead+13]
        pts = [float(pair.split(",")[0]) for pair in svg.locator("polyline").get_attribute("points").split()]
        # Recover bell column centres from row 0 / first row in this panel.
        columns = svg.locator("text.num,text.active").evaluate_all("e=>e.slice(0,6).map(v=>+v.getAttribute('x'))")
        assert pts == [columns[row.index("3")] for row in rows[12*lead:12*lead+13]]
    print("All six SVG panels agree with actual notation and bell 3 position at every row.")
    page.screenshot(path=str(base/"reviews/p16-v3-touch.png"))
    for notation in ["1234567890", "1234567890ET"]:
        out = s.check_output(["python",str(base/"tower.py"),"12",notation,"--leads","1","--format","html"],text=True)
        page.set_content(out)
        left,right = page.locator("svg text").last.evaluate("e=>[e.getBBox().x,e.getBBox().x+e.getBBox().width]")
        last = page.locator("text.num,text.active").last.evaluate("e=>e.getBBox().x+e.getBBox().width")
        assert 0 < last < left < right <= 300
        print(f"PN {notation}: rightmost bell ends at {last:.2f}; PN spans {left:.2f}–{right:.2f} of 300.")
    browser.close()
for stem in ['plain-bob-minor','turn-at-the-quay']:
    pdf = base/"editions"/(stem+".pdf")
    info = s.check_output(["pdfinfo",str(pdf)],text=True)
    assert 'Pages:           2' in info
    txt = s.check_output(["pdftotext","-layout",str(pdf),"-"],text=True)
    assert "TRUE" in txt and "Lead 01" in txt
    print(stem,"shipped A4 PDF: two pages, readable first lead and truth status.")
