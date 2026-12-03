"""Inspect the delivered PDF's pages, text, real-size rule and screenshots."""
import argparse
import json
from pathlib import Path
import pymupdf
from PIL import Image
from table import ROOT
from src.supper import NAMES, WELLS, last_lights, read_recipe


def main(directory):
    directory.mkdir(parents=True,exist_ok=True)
    doc=pymupdf.open(ROOT/'print/supper-a4.pdf')
    assert len(doc)==5
    sizes=[]; issues=[]; embedded=[]; ruler=[]; menu_checks=[]
    for no,page in enumerate(doc,1):
        w,h=page.rect.width,page.rect.height
        sizes.append([round(w*25.4/72,2),round(h*25.4/72,2)])
        assert abs(w-210*72/25.4)<.05 and abs(h-297*72/25.4)<.05
        texts=[span for block in page.get_text('dict')['blocks'] if 'lines' in block for row in block['lines'] for span in row['spans']]
        issues.extend([span['text'] for span in texts if not page.rect.contains(pymupdf.Rect(span['bbox']))])
        if no==1:
            for drawing in page.get_drawings():
                for item in drawing['items']:
                    if item[0]=='l':
                        _,p,q=item
                        length=(q-p).__abs__()*25.4/72
                        if abs(length-50)<.01 and abs(p.y-q.y)<.01:
                            ruler.append(round(length,3))
        if no>3:
            menu=read_recipe(ROOT/'recipes'/('river.json' if no==4 else 'ferry.json'))
            ink=page.get_text().splitlines()
            assert menu.title in ink
            labels=[]
            for well,portions in zip(WELLS,menu.initial):
                item=f'{portions[0]}×{portions[1]}' if portions else '空'
                label=f'{well} {item}'
                assert label in ink
                labels.append(label)
            end=last_lights(menu)
            for i,name in enumerate(NAMES):
                assert f'{i+1} {name}　愿{menu.wishes[i]}　末亮 {end[i]:02d}' in ink
            assert '首回亮席为'+'、'.join(NAMES[i] for i in menu.lights[0])+'。' in ink
            assert any('留好圈选菜号' in s for s in ink)
            menu_checks.append({'menu':menu.title,'setup':labels,'last_lights':end})
        for font in page.get_fonts():
            if font[3] not in embedded:
                assert doc.extract_font(font[0])[3]
                embedded.append(font[3])
        pix=page.get_pixmap(matrix=pymupdf.Matrix(780/h,780/h),alpha=False)
        pix.save(str(directory/f'sheet-{no}.png'))
    assert not issues and ruler
    overview=Image.new('RGB',(2000,575),'#d7d5cd')
    for i in range(5):
        with Image.open(directory/f'sheet-{i+1}.png') as im:
            im.thumbnail((388,548)); overview.paste(im,(i*400+6,13))
    overview.save(directory/'sheets-overview.png')
    doc[4].get_pixmap(matrix=pymupdf.Matrix(1,1),colorspace=pymupdf.csGRAY).save(str(directory/'ferry-monochrome.png'))
    report={'a4_mm':sizes,'calibration_mm':ruler,'embedded_font_subsets':embedded,'text_outside_page':issues,'menu_checks':menu_checks}
    (directory/'paper-check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    main(parser.parse_args().directory)
