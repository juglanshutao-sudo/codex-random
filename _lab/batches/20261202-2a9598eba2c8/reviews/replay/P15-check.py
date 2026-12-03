import json,csv,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import pymupdf as f
U=72/25.4
with TemporaryDirectory() as t:
 d=Path(t)
 job={'source':'src.pdf','sheet_mm':[210,180],'trim_mm':[90,130],'inner_safe_mm':5,'signatures':[{'sheets':2,'basis':{'spread_pt':18}},{'sheets':2,'basis':{'measured_edge_mm':1.2}}]}
 def write_job(): (d/'job.json').write_text(json.dumps(job))
 def export(name): return subprocess.run(['python','booklet.py',d/'job.json',d/name],text=True,capture_output=True)
 doc=f.open()
 for i in range(1,17):
    pg=doc.new_page(width=90*U,height=130*U);pg.insert_text((40,50),f'Origin{i}')
 doc.save(d/'src.pdf');doc.close();write_job()
 ok=export('p'); assert ok.returncode==0,ok.stderr
 for name in ['press','proof']:
    observed=[]
    with f.open(d/'p'/f'{name}.pdf') as pdf:
     for page in pdf:
        pts=sorted((w[0],w[4]) for w in page.get_text('words') if w[4].startswith('Origin'))
        dx=tuple(round(x-(105+(slot-1)*90)*U-40,3) for slot,(x,_) in enumerate(pts))
        observed.append(dx)
    print(name,observed)
    for dx,shift in zip(observed,[0,0,9,9,0,0,1.2*U,1.2*U]):
        assert abs(dx[0]-shift)<.002 and abs(dx[1]+shift)<.002
 # Source with coincident MediaBox/CropBox in PDF user space, nonzero y origin.
 with f.open(d/'src.pdf') as doc:
    for p in doc:
      box=f'[0 10 {90*U} {10+130*U}]'
      doc.xref_set_key(p.xref,'MediaBox',box);doc.xref_set_key(p.xref,'CropBox',box)
    doc.save(d/'shifted.pdf')
 with f.open(d/'shifted.pdf') as doc:
    p=doc[0];print('raw boxes',doc.xref_get_key(p.xref,'MediaBox'),doc.xref_get_key(p.xref,'CropBox'),'rotation',p.rotation,'size',p.rect,'visible',p.get_text().strip())
 job['source']='shifted.pdf';write_job();err=export('q')
 print('nonzero origin',err.returncode,err.stderr.strip())
