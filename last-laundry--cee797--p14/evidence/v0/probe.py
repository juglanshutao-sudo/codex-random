"""在一张样页上验证中文字体与复句的两次逐字回读。"""
import io
import json
import subprocess
from PIL import Image
from pathlib import Path
from collections import Counter
from fontTools import subset
from fontTools.ttLib import TTFont
import fitz

root = Path(__file__).resolve().parent
lines = [
    "一把钥匙，坠歪了围裙袋。", "师傅把我的手引到床单边。", "这头你拿着。",
    "白布鼓起来，遮住她半张脸。", "她从腰后松开那个死结。",
    "从那一边飘来一根蓝带子。", "我把两个布角递向她空出的手。",
    "我系上她那条还热的围裙。"
]
pattern = "ABCDBEDFEGFHGCHA"
text_lines = [lines[ord(c) - ord('A')] for c in pattern]
f = TTFont('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc', fontNumber=2)
s = subset.Subsetter()
s.populate(text=''.join(lines))
s.subset(f)
buf = io.BytesIO()
f.save(buf)
doc = fitz.open()
p = doc.new_page(width=420, height=595)
p.insert_font(fontname='SerifSC', fontbuffer=buf.getvalue())
for i, line in enumerate(text_lines):
    p.insert_text((45, 64 + i * 22 + (i // 4) * 14), line, fontsize=14, fontname="SerifSC")
doc.save(root/'type-probe.pdf')
doc.close()
with fitz.open(root/'type-probe.pdf') as sample:
    recovered = sample[0].get_text().splitlines()
    data = dict(pages=len(sample), lines=len(recovered), recovered=recovered,
                unique_counts=dict(Counter(recovered)), exact=recovered==text_lines,
                embedded_font_bytes=len(sample.extract_font(sample[0].get_fonts()[0][0])[3]))
    assert data['exact'] and set(data['unique_counts'].values()) == {2}
with fitz.open(root/'type-probe.pdf') as sample:
    pix=sample[0].get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
    mu=Image.frombytes('L',(pix.width,pix.height),pix.samples)
poppler=Image.open(io.BytesIO(subprocess.check_output(['/usr/bin/pdftoppm','-singlefile','-gray','-r','144',str(root/'type-probe.pdf')])))
for key,im in [('poppler',poppler),('mupdf',mu)]:
    counts=[]
    for i in range(16):
        y=64+i*22+(i//4)*14
        counts.append(sum(im.crop((85,(y-14)*2,750,(y+2)*2)).histogram()[:160]))
    data[key+'_144dpi_dark_pixels_by_line']=counts
(root/'raw.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
