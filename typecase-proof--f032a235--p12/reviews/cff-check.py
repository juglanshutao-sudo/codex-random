"""Render independent CFF conditions and read their setting back from paper."""
from pathlib import Path
import json,subprocess,sys,tempfile
import fitz
from PIL import Image
project=Path(sys.argv[1]).resolve()
directory=Path(sys.argv[2]).resolve()
directory.mkdir(parents=True,exist_ok=True)
font=Path('/usr/share/fonts/opentype/urw-base35/P052-Roman.otf')
words=directory/'words.txt'; words.write_text('AV\noffice\nHH\n')
for lig,n,du in [(0,6,10),(1,4,-9)]:
    cfg=directory/f'cfg{lig}.json'
    out=directory/f'sample{lig}'
    def cli(*args):
        subprocess.run([sys.executable,'-B','typecase.py',*map(str,args)],cwd=project,check=True)
    cli('init','--font',font,'--words',words,'--size',32,'--language','de','--feature',f'liga={lig}','--session',cfg)
    cli('render',cfg,'--out',out)
    metrics=json.loads((out/'metrics.json').read_text()); sample=metrics['samples'][1]
    assert len(sample['on']['glyphs'])==n and sample['advance_delta']==[du,0]
    with fitz.open(out/'proof.pdf') as pdf:
        text=pdf[0].get_text()
        assert all(v in text for v in (f'liga={lig}', 'ON solid','OFF outline','REGISTER'))
        p=pdf[0]; pix=p.get_pixmap(matrix=fitz.Matrix(1.25,1.25))
        Image.frombytes('RGB',(pix.width,pix.height),pix.samples).save(directory/f'paper{lig}.png')
    print('liga',lig,'office glyphs',n,'advance units',du, 'sample keys',list(sample))
    import csv
    with (out/'changes.tsv').open() as f:
        rows=list(csv.DictReader(f, delimiter='\t'))
    for i,item in enumerate(metrics['samples'],1):
        chosen=[r for r in rows if int(r['specimen'])==i]
        assert len(chosen)==len(item['off']['glyphs'])==len(item['on']['glyphs'])
        assert b''.join(r['source'].encode() for r in chosen)==item['text'].encode()
        for row,off,on in zip(chosen,item['off']['glyphs'],item['on']['glyphs']):
            for field in ('advance','offset','origin'):
                for axis,k in enumerate('xy'):
                    assert int(row[f'{field}_{k}'])==on[field][axis]-off[field][axis]
        assert sum(int(r['advance_x']) for r in chosen)==item['advance_delta'][0]
    print('CFF changes.tsv independent consistency',len(rows),'glyph records match')
