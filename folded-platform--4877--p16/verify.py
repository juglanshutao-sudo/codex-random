"""Check finished PDF geometry, printed text, physical marks and independently cropped views."""
import argparse
import json
from pathlib import Path
import sys
import unicodedata
sys.dont_write_bytecode = True
import fitz
from PIL import Image, ImageChops, ImageStat
from build import PT, image_of
from experiment import section
from inspect_grips import measure
from plates import STORIES


def practice_checks(project, artwork):
    def crop(picture,x,y,w,h):
        return picture.crop(tuple(round(v*4) for v in (x,y,x+w,y+h)))
    with fitz.open(project/"art/practice-a4.pdf") as practice:
        assert len(practice)==1
        page=practice[0]
        assert abs(page.rect.width/PT-297)<.01 and abs(page.rect.height/PT-210)<.01
        guide=image_of(page)
        assert ImageChops.difference(guide,Image.open(project/"evidence/practice-open.png")).getbbox() is None
        lengths=[(line[2].x-line[1].x)/PT for shape in page.get_drawings() for line in shape["items"]
                 if line[0]=="l" and abs(line[1].y/PT-198)<.02 and abs(line[1].x/PT-10)<.02
                 and abs(line[2].y-line[1].y)<.01]
        assert len(lengths)==1 and abs(lengths[0]-50)<.01
    readings=[]
    for center,actual_m in ((114,147.5),(148.5,148.5),(183,149.5)):
        entry=2*actual_m-90
        errors=[]
        for x,u in ((center-12,78),(center,entry)):
            delta=ImageStat.Stat(ImageChops.difference(crop(guide,x,121,12,24),crop(artwork,u,56,12,24)))
            errors.append(max(delta.mean))
        assert max(errors)<.05, errors
        readings.append({"middle_mm":actual_m,"right_source_mm":entry,"max_channel_mean_error":round(max(errors),5)})
    folded=Image.open(project/"evidence/practice-folded.png")
    for x,u in ((0,0),(90,207)):
        assert ImageChops.difference(crop(folded,x,0,90,210),crop(guide,u,0,90,210)).getbbox() is None
    # Sample both lateral extrema and the crown/base of the two rings on the folded rehearsal.
    for y,rgb in ((48,(192,70,49)),(175,(32,47,57))):
        for dx,dy in ((-3.8,0),(3.8,0),(0,-3.8),(0,3.8)):
            area=crop(folded,90+dx-.5,y+dy-.5,1,1)
            assert any(max(abs(a-b) for a,b in zip(area.getpixel((i,j)),rgb))<10
                       for j in range(area.height) for i in range(area.width))
    return {"ruler_mm":round(lengths[0],4),"clock_samples":readings,"ring_centers_y_mm":[48,175]}


def validate(project):
    records = []
    with fitz.open(project/"art/platform-a4.pdf") as src, fitz.open(project/"art/folded-witness.pdf") as witness:
        assert len(src) == len(witness) == 3, "need all three leaves"
        for n, (p, q) in enumerate(zip(src,witness)):
            dims = [p.rect.width/PT, p.rect.height/PT, q.rect.width/PT, q.rect.height/PT]
            assert max(abs(v-t) for v,t in zip(dims,(297,210,180,210))) < .01, dims
            scale_lengths=[]
            for path in p.get_drawings():
                for item in path["items"]:
                    if item[0]=="l":
                        a,b = item[1:3]
                        if abs(a.y/PT-198)<.04 and abs(a.x/PT-220)<.04 and abs(b.y-a.y)<.01:
                            scale_lengths.append(abs(b.x-a.x)/PT)
            assert len(scale_lengths)==1 and abs(scale_lengths[0]-50)<.01, scale_lengths
            text = unicodedata.normalize("NFKC",p.get_text())
            flat_text = text.replace(" ","")
            for phrase in (*STORIES[n][3:],"A4"):
                assert unicodedata.normalize("NFKC",phrase) in flat_text, phrase
            sheet=image_of(p)
            closed=image_of(q)
            expected=Image.new("RGB",(720,840))
            expected.paste(sheet.crop((0,0,360,840)),(0,0))
            expected.paste(sheet.crop((828,0,1188,840)),(360,0))
            delta=ImageStat.Stat(ImageChops.difference(expected,closed))
            assert max(delta.mean)<.02 and max(high for _,high in delta.extrema)<15, delta.mean
            for mode, actual in (("open",sheet),("folded",closed)):
                with Image.open(project/f"evidence/{mode}-{n+1}.png") as recorded:
                    assert recorded.size==actual.size
                    assert ImageChops.difference(recorded,actual).getbbox() is None
            records.append(dict(leaf=n+1, sizes_mm=[round(v,4) for v in dims],
                ruler_mm=round(scale_lengths[0],4),max_channel_mean_error=round(max(delta.mean),6),
                visible_sentence=STORIES[n][3]+STORIES[n][5]))
    for args in ((0,148.5,207,90),(90,207,207,90),(90,148.5,297,90),(90,148.5,207,-1)):
        try:
            section(*args)
        except ValueError:
            continue
        raise AssertionError(f"accepted out-of-range inputs {args}")
    assert section(90,149.5,207,180)[2]==[88,0]
    grips=measure(Image.open(project/"evidence/open-3.png"),Image.open(project/"evidence/folded-3.png"))
    assert max(grips["left_grip_mm"],grips["right_grip_mm"]) <= .5
    assert grips["open_shaft_counts"]==[1,1] and grips["folded_shaft_count"]==1
    practice=practice_checks(project,Image.open(project/"evidence/open-1.png"))
    return {"grips":grips,"practice":practice,"pages":records,"invalid_cases_rejected":4,"m_plus_one_mm_final_target_x":88}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(validate(cli.parse_args().out),ensure_ascii=False,indent=2))
