"""Check the playable expedition and the actual black-and-white printed ink."""
import argparse
import json
from pathlib import Path
from marsh import BRASSES, CLUES, FULL, LAYERS, POCKETS, RAW_TURNS, REVERSE_CUTS, composite, proof, rotate, route_rows
from play import Expedition

ROOT = Path(__file__).resolve().parent


def gameplay():
    g = Expedition()
    for cmd in ("", "go", "go westward", "go E6", "go B2", "go A0", "press 0 0 0 0", "stamp extra", "search"):
        assert not g.done
        msg = g.act(cmd)
        assert msg and g.walk == ["B2"] and not g.finds
    # A walk out and back by ordinary moves must not poison the next two legs.
    for loc in ("B1", "B2", "D2"):
        result = g.act("go " + loc)
    assert "No single path" in result and g.walk == ["B2", "B1", "B2"]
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
        detour = next(r['via'] for r in rows if r['via'] != win['via'])
        for site in (detour,win['start']):
            g.act("go "+site)
        g.act("go "+win["via"])
        if i == 0:
            # Reverse a side trip after the crossing, then resume from the mid-post.
            for site in ("D2","C2"):
                g.act("go "+site)
        g.act("go "+win["end"])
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
    assert "Cut confirmed" in g.act("search tooth") and not g.done
    assert "other marks" in g.act("search tooth porter") and not g.done
    assert "tooth" in g.act("pockets")
    assert "fifth box" in g.act("search tooth raker") and g.done
    return dict(incorrect_walks_rejected=8, retry="back and return", ordinary_detours_accepted=4, mid_bridge_retrace_accepted=True, invalid_commands=10,
                rotated_stamp_rejected=True, reverse_approach_rejected=True, wrong_cut_rejected=True,
                closing_entry=["C2","D2","tooth","raker"], wrong_pocket_rejected=True, completed=True)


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
            plate=mask(plaques,91+(i%2)*263,204+(i//2)*199,13.5)
            assert plate==expected
            printed_brasses.append(plate)
        assembled=set.union(*normalized)
        assert assembled==mask(art,64,210,15)
        assert [i for i,p in enumerate(printed_brasses) if assembled==p]==[1]
        wrong=set.union(rotate(normalized[0],1),*normalized[1:])
        assert wrong==mask(art,336,210,15) and wrong not in printed_brasses
        # Read each actual map icon against the separately printed legend, including both approaches.
        survey = render(book, 1)
        def glyph_at(x,y):
            return tuple(survey.getpixel((round(3*(x+(i-3)*1.65)),round(3*(y+(j-3)*1.65)))) < 155
                         for j in range(7) for i in range(7))
        labels=sorted(cut for marks in POCKETS.values() for cut in marks)
        glyphs={glyph_at(52+(i%5)*104,742+(i//5)*27):name for i,name in enumerate(labels)}
        assert len(glyphs) == 10
        observed=[]
        for i,(a,b,cut,_) in enumerate(BRASSES):
            post=lambda site:(82+107*(ord(site[0])-65),195+89*(int(site[1])-1))
            x1,y1=post(a); x2,y2=post(b)
            dx,dy=(x2-x1)/107,(y2-y1)/89
            near=glyphs[glyph_at(x1+dx*24,y1+dy*24)]
            far=glyphs[glyph_at(x2-dx*24,y2-dy*24)]
            assert far==cut and near==REVERSE_CUTS[i]
            observed.append(dict(approach=[a,b],here=far,reverse=near))
        import re
        assert not any(re.search(r"\b"+cut+r"\b",book[4].get_text(),re.IGNORECASE) for cut in labels)
        for crew,marks in POCKETS.items():
            assert crew.upper() in book[2].get_text() and ", ".join(marks) in book[2].get_text()
        assert len(set(len(p) for p in printed_brasses))==1
        assert all(len(a^b)==2 for i,a in enumerate(printed_brasses) for b in printed_brasses[i+1:])
        for i in range(4):
            partial=set.union(*(p for j,p in enumerate(normalized) if j!=i))
            assert sum(partial <= p for p in printed_brasses)==2
        return dict(pdf_pages=[6,2], printed_map_observations=observed, crew_pockets_read=3,
                    plate_page_contains_cuts=False, printed_plate_populations=[len(p) for p in printed_brasses], grayscale_dpi=216, printed_masks_read=12,
                    registration_mark_pairs_read=5, matching_printed_plate="C2 to D2",
                    wrong_example_changed_cells=len(wrong.symmetric_difference(assembled)))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--paper",action="store_true",help="also rasterize actual PDF sheets (needs PyMuPDF and Pillow)")
    args=parser.parse_args()
    result={"logic":proof(),"play":gameplay()}
    if args.paper:result["paper"]=paper()
    print(json.dumps(result,indent=2))
