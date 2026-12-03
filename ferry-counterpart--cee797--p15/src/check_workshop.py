"""Read the actual PDF with two extraction engines and inspect its font streams."""
import argparse,json,re,subprocess
from pathlib import Path
import fitz
def inspect(path):
    with fitz.open(path) as doc:
        pages=[p.get_text() for p in doc]
        font_records=set(row[:4] for p in doc for row in p.get_fonts())
        embedded=[row[3] for row in font_records if doc.extract_font(row[0])[3]]
    poppler=subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode().split('\f')[:6]
    keys=[['赭金纹纸','图面朝上'],['靛青纹纸','图面朝上'],['母样在上','日轮','篷窗','船体','外框'],['晨潮','装配底板','正面朝上'],['暮汐','装配底板','正面朝上'],['背签','远岭','埠岸','日轮','篷窗','渡船']]
    result={'embedded_fonts':sorted(embedded),'engines':{}}
    for eng,texts in [('PyMuPDF',pages),('Poppler',poppler)]:
        result['engines'][eng]={'total_CJK_by_page':[len(re.findall(r'[\u4e00-\u9fff]',t)) for t in texts],
         'missing_by_page':[[k for k in find if k not in re.sub(r'\s+','',t)] for t,find in zip(texts,keys)]}
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('path');p.add_argument('output');p.add_argument('--observe',action='store_true');a=p.parse_args()
    r=inspect(a.path);Path(a.output).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    if not a.observe:
        assert len(r['embedded_fonts'])>=2
        for e in r['engines'].values():assert len(e['missing_by_page'])==6 and not any(e['missing_by_page']),e
