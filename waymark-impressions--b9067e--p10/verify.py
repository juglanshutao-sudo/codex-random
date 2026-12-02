"""Check the playable expedition and the actual black-and-white printed ink."""
import argparse
import json
from pathlib import Path
from marsh import BRASSES, CLUES, FULL, LAYERS, RAW_TURNS, composite, proof, rotate, route_rows
from play import Expedition

ROOT = Path(__file__).resolve().parent


def gameplay():
    g = Expedition()
    for cmd in ("", "go", "go westward", "go E6", "go B2", "go A0", "press 0 0 0 0", "stamp extra", "search"):
        assert not g.done
        msg = g.act(cmd)
        assert msg and g.walk == ["B2"] and not g.finds
    for i,clue in enumerate(CLUES):
        rows = list(route_rows(g.walk[0], clue))
        # Play every false branch without bypassing the normal commands.
        for r in rows:
            if r["face_ok"] and r["goal_ok"]:
                win = r
                continue
            g.act("go " + r['via'])
            g.act("go " + r['end'])
            assert g.act("stamp").startswith("No impression")
            g.act("back")
            assert g.walk[-1] == r['via']
            g.act("return")
            assert len(g.finds) == i and len(g.walk) == 1
        for site in [win["via"], win["end"]]:
            g.act("go " + site)
        g.act("stamp")
        assert len(g.finds) == i+1
    assert "quarter" in g.act("press 34 4 -2 x")
    g.act("press 0 1 2 0")
    for site in ("D3","C3","C2","D2"):
        g.act("go "+site)
    assert "disagrees" in g.act("search tooth")
    g.act("press 3 1 2 0")
    g.act("go C2")
    assert "star" in g.act("look") and "disagrees" in g.act("search star")
    g.act("go D2")
    assert "disagrees" in g.act("search star")
    assert "fifth box" in g.act("search tooth") and g.done
    return dict(incorrect_walks_rejected=8, retry="back and return", invalid_commands=10,
                rotated_stamp_rejected=True, reverse_approach_rejected=True, wrong_cut_rejected=True,
                closing_entry=["C2","D2","tooth"], completed=True)


def paper():
    import fitz
    from PIL import Image
    def render(doc, pg):
        pix=doc[pg].get_pixmap(matrix=fitz.Matrix(3,3), colorspace=fitz.csGRAY)
        return Image.frombytes("L",(pix.width,pix.height),pix.samples)
    def mask(img,x,y,u):
        # Sample away from the little white hatch at the center of each ink cell.
        return {(i,j) for j in range(9) for i in range(9)
                if img.getpixel((round(3*(x+(i+.14)*u)),round(3*(y+(j+.14)*u))))<155}
    def corners(img,x,y,u,raw):
        # Distinguish ring (center uninked, rim inked) and triangle (filled center).
        result={}
        for col,row in [(0,0),(8,0),(0,8),(8,8)]:
            cx=x+(-.49 if col==0 else 9.49)*u
            cy=y+(-.49 if row==0 else 9.49)*u
            center=img.getpixel((round(cx*3),round(cy*3)))
            rim=img.crop((round((cx-.3*u)*3),round((cy-.3*u)*3),
                          round((cx+.3*u)*3),round((cy+.3*u)*3))).getextrema()[0]
            result[(col,row)]="triangle" if center<140 else ("ring" if rim<140 else "empty")
        from marsh import rotate_cell
        assert result[rotate_cell((0,0),raw)]=="triangle"
        assert result[rotate_cell((8,0),raw)]=="ring"
        assert list(result.values()).count("empty")==2
    names=["field-book","keepers-key"]
    with fitz.open(ROOT/"print"/(names[0]+".pdf")) as book, fitz.open(ROOT/"print"/(names[1]+".pdf")) as key:
        assert (len(book),len(key))==(6,2)
        stamps=render(book,5); plaques=render(book,4); art=render(key,1); bed=render(book,3)
        corners(bed,382,568,14,0)
        assert mask(bed,382,568,14)==set()
        normalized=[]
        for i in range(4):
            x,y=84+(i%2)*262,239+(i//2)*263
            raw=mask(stamps,x,y,14)
            corners(stamps,x,y,14,RAW_TURNS[i])
            assert raw==rotate(LAYERS[i],RAW_TURNS[i])
            normalized.append(rotate(raw,-RAW_TURNS[i]))
        printed_brasses=[]
        for i,(_,_,_,expected) in enumerate(BRASSES):
            plate=mask(plaques,47+(i%2)*263,204+(i//2)*199,11.5)
            assert plate==expected
            printed_brasses.append(plate)
        assembled=set.union(*normalized)
        assert assembled==mask(art,64,210,15)
        assert [i for i,p in enumerate(printed_brasses) if assembled==p]==[1]
        wrong=set.union(rotate(normalized[0],1),*normalized[1:])
        assert wrong==mask(art,336,210,15) and wrong not in printed_brasses
        return dict(pdf_pages=[6,2], grayscale_dpi=216, printed_masks_read=12,
                    registration_mark_pairs_read=5, matching_printed_plate="C2 to D2",
                    wrong_example_changed_cells=len(wrong.symmetric_difference(assembled)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--paper",action="store_true",help="also rasterize actual PDF sheets (needs PyMuPDF and Pillow)")
    args=parser.parse_args()
    result={"logic":proof(),"play":gameplay()}
    if args.paper:result["paper"]=paper()
    print(json.dumps(result,indent=2))
