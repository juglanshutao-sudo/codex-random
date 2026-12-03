"""验证已排印的成品，并把数值、PDF 图版和反例写入 evidence。"""
import json
import subprocess
import io
from PIL import Image
from collections import Counter
from pathlib import Path
import fitz

root=Path(__file__).resolve().parent
ed=root/'edition'
evidence=root/'evidence'
poems=json.loads((root/'poems.json').read_text())
# 从投稿格式独立列出每个原句出现的行号（自 1 起算）。
pairs=((1,16),(2,5),(3,14),(4,7),(6,9),(8,11),(10,13),(12,15))

def check(lines):
    return len(lines)==16 and len(set(lines))==8 and all(lines[a-1]==lines[b-1] for a,b in pairs)

def main():
    out={'body':[], 'negative_controls':{}}
    pdf=ed/'last-laundry.pdf'
    with fitz.open(pdf) as d:
        assert len(d)==8
        out['size_pt']=list(d[0].rect)
        out['bookmarks']=d.get_toc()
        out['pages']=len(d)
        for i,poem in enumerate(poems):
            n=2+i*2
            assert abs(d[n].rect.width-148*72/25.4)<.001
            assert abs(d[n].rect.height-210*72/25.4)<.001
            # 按公开的 PDF 坐标从已经嵌好字的出品取正文，不访问构建器。
            region=fitz.Rect(35,125,385,528)
            spans=[line['spans'][0] for block in d[n].get_text('dict',clip=region)['blocks']
                   for line in block.get('lines',[])]
            lines=[s['text'] for s in spans]
            assert check(lines)
            assert list(dict.fromkeys(lines))==poem['lines']
            ys=[round(s['origin'][1],1) for s in spans]
            deltas=[round(r-l,1) for l,r in zip(ys,ys[1:])]
            assert [k for k,v in enumerate(deltas,1) if v>25]==[4,8,12]
            exported=subprocess.check_output(['pdftotext','-f',str(n+1),'-l',str(n+1),'-raw',str(pdf),'-']).decode()
            assert all(exported.count(s)==2 for s in lines)
            assert '背页' not in d[n].get_text() and '背页' in d[n+1].get_text()
            for v in poem['voices']:
                assert v in d[n+1].get_text()
            read=(ed/'reading.txt').read_text()
            assert '\n\n'.join('\n'.join(lines[k:k+4]) for k in (0,4,8,12)) in read
            # 第二个 PDF 引擎实际画出像素。每一个正文行单独测深色墨点。
            pgm=subprocess.check_output(['/usr/bin/pdftoppm','-f',str(n+1),'-l',str(n+1),
                       '-r','144','-gray','-singlefile',str(pdf)])
            rendered=Image.open(io.BytesIO(pgm))
            pix=d[n].get_pixmap(matrix=fitz.Matrix(2,2),colorspace=fitz.csGRAY)
            mupdf_image=Image.frombytes('L',(pix.width,pix.height),pix.samples)
            mupdf_ink=[]
            ink=[]
            for y in ys:
                box=(95,int((y-14)*2),735,int((y+2)*2))
                ink.append(sum(rendered.crop(box).histogram()[:160]))
                mupdf_ink.append(sum(mupdf_image.crop(box).histogram()[:160]))
            assert min(ink)>180 and min(mupdf_ink)>180,(ink,mupdf_ink)
            out['body'].append(dict(title=poem['title'],page=n+1,back=n+2,counts=dict(Counter(lines)),
                                    pdf_lines=lines,baseline_deltas_pt=deltas,dark_pixels_per_line=ink,mupdf_dark_pixels_per_line=mupdf_ink,
                                    widest_right_edge_pt=max(round(s['bbox'][2],2) for s in spans)))
        for name,edits in {
             '末次句号改问号':lambda x: x[:13]+[x[13][:-1]+'？']+x[14:],
             '删除第四节末行':lambda x:x[:-1],
             '第四节前两行互换':lambda x:x[:12]+[x[13],x[12]]+x[14:],
             '合并两个独立原句':lambda x:[x[0] if s==x[1] else s for s in x]}.items():
            ok=check(edits(lines))
            assert not ok
            out['negative_controls'][name]='检测到格式破坏'
        for p in d:
            pix=p.get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False)
            pix.save(evidence/'blind'/f'leaf-{p.number+1:02}.png')
        for p in d:
            for block in p.get_text('dict')['blocks']:
                for line in block.get('lines',[]):
                    b=fitz.Rect(line['bbox'])
                    assert b.x0>=18 and b.x1<=p.rect.width-18 and b.y0>=15 and b.y1<=p.rect.height-12, (p.number,b)
        out['fonts']=[{'name':f[3], 'embedded_bytes':len(d.extract_font(f[0])[3])} for f in d[2].get_fonts()]
        assert all(f['embedded_bytes']>2000 for f in out['fonts'])
    sheet=Image.new('RGB',(4*325,2*463),'#aaa69a')
    for i,path in enumerate(sorted((evidence/'blind').glob('leaf-*.png'))):
        im=Image.open(path)
        im.thumbnail((318,453))
        sheet.paste(im,(i%4*325,i//4*463))
    sheet.save(evidence/'print-contact.jpg',quality=86)
    out['pdffonts']=subprocess.check_output(['pdffonts',str(pdf)]).decode().splitlines()
    (evidence/'edition-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(f"{out['pages']} 页；{len(out['body'])} 首 × 16 行；4 项反例触发；{len(out['fonts'])} 款嵌入字体。")

if __name__=='__main__':
    main()
    from editorial_check import verify_editorial
    from score_check import check_score
    verify_editorial()
    print(f'{len(check_score())} 张分谱核对正文、换声、实际墨迹和三个声部反例。')
