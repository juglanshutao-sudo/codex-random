"""Print real CLI exports and read back each physical page with PyMuPDF."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def export_print(browser, draft, role, dest):
    with tempfile.TemporaryDirectory() as work:
        packet = Path(work) / "actor"
        subprocess.run([sys.executable, str(ROOT / "sides.py"), "export", str(draft),
                        "--role", role, "--out", str(packet)], check=True, capture_output=True)
        page = browser.new_page(viewport={"width": 1100, "height": 930})
        page.set_content((packet/"sides.html").read_text(encoding="utf-8"))
        rows = page.locator(".line").evaluate_all("""nodes => nodes.map(n => ({
            line: Number(n.dataset.line), text: n.querySelector('.verbatim')?.textContent ?? n.textContent
        }))""")
        # Rejoin slices by source line. Each of these fixtures uses each source row once.
        joined = {}
        for row in rows:
            joined[row["line"]] = joined.get(row["line"], "") + row["text"]
        index = json.loads((packet/"index.json").read_text(encoding="utf-8"))
        expected = {r["line"]: r["text"] for scene in index["pages"] for b in scene["beats"]
                    for v in b["cues"]+b["voices"] for r in v["lines"]}
        assert joined == expected
        page.pdf(path=dest, prefer_css_page_size=True, print_background=True)
        page.set_viewport_size({"width":390,"height":844})
        assert not page.evaluate("document.documentElement.scrollWidth > innerWidth")
        page.close()
        return json.loads((packet/"index.json").read_text(encoding="utf-8"))


def check_long(browser, target):
    draft = ROOT / "examples/long.fountain"
    index = export_print(browser, draft, "Lin", target / "long.pdf")
    fingerprint = hashlib.sha256(draft.read_bytes()).hexdigest()[:8]
    all_beats = []
    pages = []
    with fitz.open(target / "long.pdf") as doc:
        for n, page in enumerate(doc, 1):
            text = page.get_text()
            cues = re.findall(r"cue number (\d+)\.", text)
            mine = re.findall(r"scene, number (\d+)\.", text)
            assert mine and cues == mine, (n, cues, mine)
            assert "Lin" in text and "Scene 23A" in text and fingerprint in text, (n,text)
            assert f"Page {n} / {len(doc)}" in text, (n,text)
            all_beats.extend(mine)
            pages.append({"page": n, "beats": [mine[0], mine[-1]], "count":len(mine)})
        pix = doc[1].get_pixmap(matrix=fitz.Matrix(1, 1))
        pix.save(target / "long-page-2.png")
    assert all_beats == [f"{n:02}" for n in range(1,41)]
    assert len(index["pages"][0]["beats"]) == 40
    return pages


def check_dual(browser, target):
    draft = ROOT / "examples/dual-stress.fountain"
    index = export_print(browser, draft, "Lin", target / "dual.pdf")
    digest = index["sha256"][:8]
    pages = []
    markers = []
    all_text = []
    right_type = []
    with fitz.open(target / "dual.pdf") as doc:
        for n, page in enumerate(doc, 1):
            text = page.get_text()
            assert f"Page {n} / {len(doc)}" in text and digest in text and "Scene 31B" in text
            assert "SPEAK TOGETHER" in text and "PORTER" in text and "YOUR LINE" in text
            assert "Left take " in text or "Right take " in text
            for word in page.get_text("words"):
                assert 0 <= word[0] < word[2] <= page.rect.width + 1
                assert 0 <= word[1] < word[3] <= page.rect.height + 1
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        # Right-hand dialogue is set in 13pt type; captions use a smaller face.
                        if span["bbox"][0] > page.rect.width / 2 and abs(span["size"]-13)<0.05:
                            right_type.append(span["text"])
            left = re.findall(r"Left take (\d+)\.", text)
            markers.extend(left)
            all_text.append(text)
            pages.append({"page":n,"left_count":len(left)})
        assert len(doc) > 1
        doc[1].get_pixmap().save(target / "dual-page-2.png")
    assert markers == [f"{n:02}" for n in range(1,41)]
    combined = "".join(all_text)
    assert "Right take 01." in combined and "Right take 02." in combined
    assert "Voice finished" in combined
    assert "chars" in combined
    voice = index["pages"][0]["beats"][0]["voices"][1]
    assert "".join(right_type) == "".join(row["text"] for row in voice["lines"])
    return pages


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        result = {"long":check_long(browser,args.dest), "dual":check_dual(browser,args.dest)}
        browser.close()
    result["chromium"] = browser.version
    (args.dest/"audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
