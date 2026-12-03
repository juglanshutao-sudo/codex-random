"""P16 review using the public CLI, the shipped sheet and Chromium print output."""
import json
from pathlib import Path
import subprocess as s
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

base = Path(__file__).resolve().parents[1]
def cli(*args):
    return s.run(["python", str(base / "tower.py"), *args], capture_output=True, text=True)
def doc(*args):
    out = cli(*args, "--format", "json")
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)
pb = doc("6", "x16x16x16,12")
print("Plain Bob Minor heads:", ",".join(pb["rows"][::12]))
assert len(set(pb["rows"][:-1])) == 60 and pb["rows"][0] == pb["rows"][-1]
false = doc("4", "x14x14x14x14x", "--leads", "1")
print("False witness:", false["first_repeat"])
assert false["first_repeat"] == {"row":"1234","first":0,"again":8}
g = doc("5", "3,1.5.1.5.1")
print("Grandsire Doubles:", g["leads"], len(g["rows"])-1, g["rows"][10], g["first_repeat"])
for args in [("5","x"),("4","x","--leads","100001")]:
    print("Boundary",args,cli(*args).returncode)
with TemporaryDirectory() as td, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1240,"height":900})
    page.set_content((base / "editions/plain-bob-minor.html").read_text())
    print("Shipped panel ranges:",page.locator(".range").all_inner_texts())
    expected = [row.index("2") for row in pb["rows"]]
    for n, svg in enumerate(page.locator("svg").all()):
        pts = svg.locator("polyline").get_attribute("points")
        pos = [round((float(pair.split(",")[0])-52)/34) for pair in pts.split()]
        assert pos == expected[12*n:12*n+13]
    pdf = Path(td)/"test.pdf"
    page.pdf(path=str(pdf),prefer_css_page_size=True,print_background=True)
    info = s.check_output(["pdfinfo",pdf],text=True)
    print([line for line in info.splitlines() if line.startswith("Pages:")][0])
    page.screenshot(path=str(base/"reviews/p16-v1-sheet.png"))
    # At 12 bells a legal long change can exceed the SVG. This changes no bell.
    long = cli("12","1234567890","--leads","1","--format","html")
    assert long.returncode == 0
    page.set_content(long.stdout)
    print("Longest PN:",page.locator("svg text").last.text_content(),
          "bbox right",page.locator("svg text").last.evaluate("e=>e.getBBox().x+e.getBBox().width"),
          "viewBox right",page.locator("svg").get_attribute("viewBox"))
    browser.close()
