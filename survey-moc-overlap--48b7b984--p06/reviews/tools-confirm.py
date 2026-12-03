"""Validate both real external RANGE inputs and inspect endpoint bytes for each output."""
import json,sys,tempfile,subprocess as sp
from pathlib import Path
from mocpy import MOC
from astropy.io import fits
snap,src=map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 A,B=[MOC.from_fits(src/f) for f in ('P-GALEXGR6-AIS-FUV.fits','P-SDSS9-r.fits')]
 for obj,f in ((A,'a'),(B,'b')):obj.save(t/(f+'.fits'),format='fits')
 def run(a,b,op,out):
  return sp.run([sys.executable,'-B',snap/'moc.py',op,a,b,'--out',out,'--format','both','--fits-encoding','range'],capture_output=True,text=True)
 for op in ['intersection','union','difference']:
  o=t/op;run(t/'a.fits',t/'b.fits',op,o).check_returncode()
  expected=getattr(A,op)(B).to_depth29_ranges.tolist()
  with fits.open(o/'footprint.fits') as h:
   assert h[1].header['ORDERING']=='RANGE'
   seq=[int(v) for v in h[1].data.field(0)]
  assert list(map(list,zip(seq[::2],seq[1::2])))==expected
  assert MOC.load(o/'footprint.moc',format='ascii').to_depth29_ranges.tolist()==expected
  assert MOC.from_fits(o/'footprint.fits').to_depth29_ranges.tolist()==expected
  rep=json.loads((o/'report.json').read_text());assert rep['inputs']['A']['input_range_pairs']==len(A.to_depth29_ranges)
  print(op,'RANGE input -> RANGE/ASCII outputs and raw K endpoints identical',len(expected))
 for i,(endpoints,order) in enumerate([([0,1,8],29),([2,2],29),([1,3,2,4],29),([0,1],28),([0,12*4**29+1],29)]):
  f=t/f'damaged{i}.fits';o=t/f'refused{i}'
  h=fits.BinTableHDU.from_columns([fits.Column(name='RANGE',format='K',array=endpoints)])
  h.header.update(ORDERING='RANGE',MOCVERS='2.0',MOCDIM='SPACE',COORDSYS='C',MOCORD_S=order);h.writeto(f)
  result=run(f,t/'b.fits','difference',o)
  assert result.returncode==2 and not o.exists()
 print('odd endpoint count, zero-width, overlapping, unaligned and out-of-sky RANGE rejected; no outputs')
