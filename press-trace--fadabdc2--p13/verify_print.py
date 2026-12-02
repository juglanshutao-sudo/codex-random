"""Independent black-box checks, including text read back from the actual PDF."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

import pymupdf

PROJECT = Path(__file__).resolve().parent


def run(*args):
    return subprocess.check_output([sys.executable, "-B", str(PROJECT/"press_trace.py"), *map(str,args)],text=True)


def extract_cell(page, left, right, row):
    scale = page.rect.width / 1120
    baseline = 316 + row*34
    box = pymupdf.Rect(left*scale, (baseline-24)*scale, right*scale, (baseline+8)*scale)
    return " ".join(page.get_textbox(box).split())


def compare_route(pdf, first_page, expected, name):
    read = []
    for i, (count,x,y) in enumerate(expected):
        index,row = divmod(i,12)
        page = pdf[first_page+index]
        assert name in page.get_text().splitlines()
        data = [extract_cell(page, a,b,row) for a,b in [(44,200),(520,668),(674,816)]]
        assert list(map(Decimal,data)) == [Decimal(str(n)) for n in (count,x,y)], (i,data,(count,x,y))
        read.append(data[0])
    return read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-evidence",action="store_true",help="refresh evidence/long-route.pdf")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = PROJECT/"examples/long-route.json"
        d = json.loads(source.read_text(),parse_float=Decimal)
        a,b = d["pictures"]
        expected = [[a["count"],*a["positions"]["Lee"]],*a["via"]["Lee"],[b["count"],*b["positions"]["Lee"]]]
        run("compile",source,root/"long","--pdf")
        with pymupdf.open(root/"long/booklet.pdf") as pdf:
            assert len(pdf) == 8  # map, 6 Lee pages, 1 Paz page
            counts = compare_route(pdf,1,expected,"Lee")
            assert len(counts) == 66 and len(set(counts)) == 66
            compare_route(pdf,7,[(0,7.2,0.8),(65,7.2,0.8)],"Paz")
            assert extract_cell(pdf[7],820,985,1) == "Hold"
            assert extract_cell(pdf[7],990,1077,1) == "0"
            for pg in pdf:
                assert 841 < pg.rect.width < 843 and 595 < pg.rect.height < 596
                for word in pg.get_text("words"):
                    x0,y0,x1,y1=word[:4]
                    assert 0<=x0<x1<=pg.rect.width and 0<=y0<y1<=pg.rect.height
            if args.save_evidence:
                copyfile(root/"long/booklet.pdf", PROJECT/"evidence/long-route.pdf")
        calls = [json.loads(line) for line in run("calls",source,"Lee").splitlines()]
        assert len(calls)==66
        for row, (count,x,y) in zip(calls, expected):
            assert list(map(Decimal,[row["count"],row["x_m"],row["y_m"]])) == [Decimal(str(n)) for n in (count,x,y)]
        print("PASS · 8 real A4 PDF pages, 66 exact Lee count/x/y triples read back across 6 call cards, 2 Paz positions and a zero-pace hold")
        # Same geometry, two timings. The handout itself must teach both.
        def fixture(t, lo=0, hi=8):
            return {"format":"press-trace/1","title":"Waymark","stage_m":[8,6],"clearance_m":.2,
                    "cast":["A","B","C"],"pictures":[
                        {"name":"Edge","count":lo,"positions":{"A":[0,2],"B":[7,5],"C":[7,5]},"via":{"A":[[t,2,4]]}},
                        {"name":"Far edge","count":hi,"positions":{"A":[4,2],"B":[7,5],"C":[7,5]}}]}
        for mark in (2,6):
            src = root/f"wp-{mark}.json"
            src.write_text(json.dumps(fixture(mark)))
            dest = root/f"wp-{mark}"
            run("compile",src,dest,"--pdf")
            with pymupdf.open(dest/"booklet.pdf") as pdf:
                assert f"1 @ {mark}" in pdf[0].get_text()
                compare_route(pdf,1,[(0,0,2),(mark,2,4),(8,4,2)],"A")
        src=root/"large.json"
        src.write_text(json.dumps(fixture(100000.5,100000,100001)))
        run("compile",src,root/"large","--pdf")
        with pymupdf.open(root/"large/booklet.pdf") as pdf:
            assert "100000 — 100001" in " ".join(pdf[0].get_text().split())
            compare_route(pdf,1,[(100000,0,2),(100000.5,2,4),(100001,4,2)],"A")
        # A rational witness between source counts one nanocount apart.
        d=fixture(4)
        del d["pictures"][0]["via"]
        d["pictures"][0].update(count=100000)
        d["pictures"][1].update(count=100000.000000001)
        d["pictures"][0]["positions"].update(A=[0,1], B=[1,1],C=[7,5])
        d["pictures"][1]["positions"].update(A=[3,1], B=[1,1],C=[7,5])
        src.write_text(json.dumps(d))
        run("compile",src,root/"tiny","--pdf")
        with pymupdf.open(root/"tiny/booklet.pdf") as pdf:
            first = " ".join(pdf[0].get_text().split())
            assert "100000 — 100000.000000001" in first
            assert "≈100000.000000000333" in first
        print("PASS · distinct count-2/count-6 call sheets and map annotations, large-count bounds and interior nanocount witness in actual PDF text")


if __name__=="__main__":
    main()
