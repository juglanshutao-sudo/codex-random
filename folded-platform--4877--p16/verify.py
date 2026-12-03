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
from plates import STORIES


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
    return {"pages":records,"invalid_cases_rejected":4,"m_plus_one_mm_final_target_x":88}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=Path(__file__).resolve().parent)
    print(json.dumps(validate(cli.parse_args().out),ensure_ascii=False,indent=2))
