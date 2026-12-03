import csv,json,subprocess,tempfile
from pathlib import Path
import pymupdf as mupdf
U=72/25.4
def run(job,out,want=0):
 p=subprocess.run(['python','booklet.py',str(job),str(out)],capture_output=True,text=True)
 assert p.returncode==want,(p.returncode,p.stderr)
 if want:assert not out.exists()
 return p.stderr if want else p.stdout
with tempfile.TemporaryDirectory() as t:
 d=Path(t);job=d/'job.json'
 src=d/'src.pdf';w,h=90*U,130*U
 with mupdf.open() as doc:
  for i in range(32):
   pg=doc.new_page(width=w,height=h);pg.insert_text((48,75),'Spot'+str(i+1),fontsize=10)
  for pg in doc:
   rect=f'[-13 10 {w-13} {h+10}]'
   for key in ['CropBox','MediaBox']:doc.xref_set_key(pg.xref,key,rect)
  doc.save(src)
 layers=[0,None,.4,None,None,1.6];params={'source':src.name,'trim_mm':[90,130],'sheet_mm':[210,180],'inner_safe_mm':3,
 'signatures':[{'sheets':6,'basis':{'edge_profile_mm':layers}},{'sheets':2,'basis':{'edge_profile_mm':[0,0]}}]}
 job.write_text(json.dumps(params));out=d/'ok';print(run(job,out).strip())
 expected=[0,.2,.4,.8,1.2,1.6,0,0]
 cal=list(csv.DictReader((out/'calibration.csv').open()))
 assert [float(x['applied_edge_mm']) for x in cal]==expected
 assert [(int(x['anchor_from_sheet']),int(x['anchor_to_sheet'])) for x in cal]==[(1,1),(1,3),(3,3),(3,6),(3,6),(6,6),(1,1),(2,2)]
 with mupdf.open(src) as doc:
  source_words={pg.get_text('words')[0][4]:pg.get_text('words')[0][:2] for pg in doc}
 sign_specs=[(1,6),(25,2)];expect_pair=[]
 for start,k in sign_specs:
  last=start+4*k-1
  for z in range(k):
   i,j=start+2*z,last-2*z
   expect_pair.extend([(j,i),(i+1,j-1)])
 for kind in ['press','proof']:
  worst=0
  with mupdf.open(out/(kind+'.pdf')) as doc:
   for i,pg in enumerate(doc):
    ws=sorted(w for w in pg.get_text('words') if w[4].startswith('Spot'))
    assert tuple(int(v[4][4:]) for v in ws)==expect_pair[i]
    for j,(x,y,_,_,ident,*_) in enumerate(ws):
     srcx,srcy=source_words[ident]
     errx=x-srcx-(15+j*90)*U-(1-2*j)*expected[i//2]*U
     erry=y-srcy-25*U
     worst=max(worst,abs(errx),abs(erry))
  print(kind,'16 faces, 32 markers, max error pt',worst);assert worst<.002
 print('applied mm',expected,'anchors',[(x['anchor_from_sheet'],x['anchor_to_sheet']) for x in cal])
 params['signatures'][0]['basis']['edge_profile_mm']=[0,None,.5,None,.4,1];job.write_text(json.dumps(params))
 print('declining',run(job,d/'bad',2).strip())
 params['signatures'][0]['basis']['edge_profile_mm']=layers
 with mupdf.open(src) as doc:
  pg=doc[0];doc.xref_set_key(pg.xref,'CropBox',f'[-13 10 {w-14} {h+10}]');doc.save(d/'bad-box.pdf')
 params['source']='bad-box.pdf';job.write_text(json.dumps(params));print('unequal box',run(job,d/'badbox',2).strip())
