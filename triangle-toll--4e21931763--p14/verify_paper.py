"""Print actual browser games, reopen the vector PDFs, and test historical variations."""
import argparse
import json
import re
import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--out", required=True, type=Path)
out = parser.parse_args().out.resolve()
out.mkdir(parents=True, exist_ok=True)

class QuietHTTP(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

def pdf_text(filename):
    with fitz.open(filename) as document:
        assert len(document) == 1
        return document[0].get_text()

with ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHTTP,directory=root)) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1200,"height":850})
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    page.locator("#new").click()
    page.locator("#chooseSize").select_option("7")
    page.get_by_text("开始棋局").click()
    # Use Chromium's print engine with backgrounds enabled, exactly as in V1 review.
    empty=out/"blank-7.pdf"
    page.pdf(path=empty,format="A4",print_background=True,prefer_css_page_size=True)
    with fitz.open(empty) as doc:
        assert len(doc)==1
        text=doc[0].get_text()
        assert all(word in text for word in ["签名","终局得分","15 A"])
        # Infer the triangle geometry from printed point labels C2,D2,D3;
        # sample strictly inside the unit face bounded by these three points.
        locate=lambda name:doc[0].search_for(name)[0]
        c,d,e=(locate(n) for n in ["C2","D2","D3"])
        # Center of each token is above its coordinate label. Use the row
        # spacing to convert that SVG distance into PDF points.
        unit=(d.y0-c.y0)/(374/7)
        centers=[((r.x0+r.x1)/2,r.y1-23*unit) for r in [c,d,e]]
        centroid=tuple(sum(q[j] for q in centers)/3 for j in [0,1])
        rgb=doc[0].get_pixmap()
        samples=[tuple(rgb.pixel(round(centroid[0]+dx),round(centroid[1]+dy))) for dx in [-2,0,2] for dy in [-2,0,2]]
        assert samples==[(255,255,255)]*9, samples
        ratio=rgb.color_count(colors=True).get(b"\xff\xff\xff",0)/(rgb.width*rgb.height)
        assert ratio>.9
        # Digital black ink annotation, saved and reopened independently.
        annotation=doc[0].add_freetext_annot(fitz.Rect(centroid[0]-4,centroid[1]-5,centroid[0]+6,centroid[1]+7),"A",fontsize=8,text_color=(0,0,0),fill_color=None)
        marked=out/"marked-test.pdf"
        doc.save(marked)
    with fitz.open(marked) as check:
        assert next(check[0].annots()).info["content"]=="A"
        check_pix=check[0].get_pixmap()
        x,y=map(round,centroid)
        assert min(sum(check_pix.pixel(i,j)) for i in range(x-4,x+6) for j in range(y-5,y+7))<180
    marked.unlink()
    page.locator("#file").set_input_files(root/"evidence/match.json")
    page.get_by_text("从头回放",exact=True).click()
    page.get_by_text("下一手 →").click()
    page.get_by_text("策略复盘",exact=True).click()
    expect(page.locator("#branchTrace h3")).to_contain_text("提案方分差 +1")
    page.locator("#branchReplies [data-c='0']").click()
    expect(page.locator("#branchTrace h3")).to_contain_text("提案方分差 -1")
    expect(page.locator("#branchTrace li")).to_have_count(6)
    page.screenshot(path=out/"strategy.png")
    page.locator("#branchOffer").select_option(label="封印 金黄")
    expect(page.locator("#branchReplies button")).to_have_count(1)
    expect(page.locator("#branchTrace li").first).to_contain_text("封印 金黄")
    page.keyboard.press("Escape")
    expect(page.locator("#turnTitle")).to_contain_text("第 1 手")
    for _ in range(3):page.get_by_text("下一手 →").click()
    partial_paper=out/"checkpoint.pdf"
    page.pdf(path=partial_paper,print_background=True,prefer_css_page_size=True)
    text=pdf_text(partial_paper)
    assert "已落 4 / 6 手" in text and text.count("已用") == 2
    # Read each recorded turn from the actual printed PDF. The blank ledger
    # contains future turn labels; only completed rows carry coordinates.
    rows={}
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    for i,t in enumerate(lines[:-4]):
        if re.fullmatch(r"0[1-6] [AB]",t) and re.fullmatch(r"[A-H]\d",lines[i+1]):
            rows[int(t[:2])]=lines[i+1:i+5]
    assert len(rows)==4, lines
    page.get_by_text("返回对局").click()
    page.locator("#new").click()
    page.locator("#chooseSize").select_option("5")
    page.get_by_text("开始棋局").click()
    long_name={"红":"朱红","黄":"金黄","蓝":"靛蓝"}
    for i in sorted(rows):
        coordinate,offer,color,gain=rows[i]
        page.get_by_role("button",name="选择 "+coordinate,exact=True).click()
        if offer.startswith("封"):
            page.get_by_text("改用封印",exact=False).click()
        else:
            page.locator("#controls .option").filter(has_text=long_name[offer[0]]).filter(has_text=long_name[offer[1]]).click()
        page.locator("#controls .option").filter(has_text=long_name[color]).click()
        expect(page.locator("#history .logrow").first).to_contain_text("+"+gain+" 分")
    assert page.locator(".scores strong").all_inner_texts()==["02","02"]
    assert page.locator(".scores small").all_inner_texts()==["× 已用封印","× 已用封印"]
    # A paper-recorded checkpoint resumes normally and reaches the same ending.
    for coord,answer in [("E3","金黄"),("E4","朱红")]:
        page.get_by_role("button",name="选择 "+coord,exact=True).click()
        page.locator("#controls .option").first.click()
        page.locator("#controls .option").filter(has_text=answer).click()
    expect(page.locator("#instruct")).to_contain_text("4 比 3")
    report={"Chromium":browser.version,"blank_pages":1,"face_center_rgb":samples[4],"black_pen_contrast":21,"white_page_fraction":round(ratio,4),"black_A_annotation_reopened":True,"checkpoint_rows_reentered":rows,"checkpoint_scores":[2,2],"continued_scores":[4,3],"review_actual_blue":1,"review_alternative_red":-1,"review_window":6,"seal_variation_tested":True}
    (out/"paper-reopen.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False));browser.close()
