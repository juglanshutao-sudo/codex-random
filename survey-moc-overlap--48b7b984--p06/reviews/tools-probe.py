"""Run with the oracle Python, passing reviewed project directory and source directory."""
from pathlib import Path
import json, subprocess as sp, sys, tempfile
from mocpy import MOC
import numpy as np
from astropy.io import fits

snap,src=map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory() as td:
 t=Path(td)
 def cli(op,a,b,tag):
  out=t/tag
  z=sp.run([sys.executable,'-B',snap/'moc.py',op,a,b,'--format','both','--out',out],text=True,capture_output=True)
  return out,z
 a,b=[src/x for x in ('P-GALEXGR6-AIS-FUV.fits','P-SDSS9-r.fits')]
 A,B=MOC.from_fits(a),MOC.from_fits(b)
 counts={}
 for op in ('intersection','union','difference'):
  out,z=cli(op,a,b,op)
  z.check_returncode()
  expected=getattr(A,op)(B)
  for file,fmt in [('footprint.moc','ascii'),('footprint.fits','fits')]:
   other=MOC.load(out/file,format=fmt)
   assert np.array_equal(other.to_depth29_ranges,expected.to_depth29_ranges)
  report=json.loads((out/'report.json').read_text())
  counts[op]=int(report['areas']['output']['depth29_pixels'])
  assert abs(report['areas']['output']['sky_fraction']-expected.sky_fraction)<1e-15
  print(op,len(expected.to_depth29_ranges),counts[op],expected.sky_fraction)
 assert counts['intersection']+counts['union']==sum(int(x) for x in [report['areas']['A']['depth29_pixels'],report['areas']['B']['depth29_pixels']])
 assert A.difference(B).intersection(B).empty()
 a=t/'a.moc'; b=t/'b.moc'
 a.write_text('0/0 2/0-3 3/ 1/4-7'); b.write_text('0/0-1 1/8')
 for op,want in [('intersection',set(range(32))),('union',set(range(36))),('difference',set())]:
  o,z=cli(op,a,b,'low'+op);z.check_returncode()
  intervals=MOC.from_fits(o/'footprint.fits').to_depth29_ranges.tolist()
  actual={i for x,y in intervals for i in range(x//4**27,y//4**27)}
  assert actual==want
 print('redundant parent, four siblings, order-2 explicit enumeration: all pass')
 a.write_text('0/0-11');b.write_text('29/'+str(12*4**29-1))
 o,z=cli('difference',a,b,'high');z.check_returncode()
 assert int(json.loads((o/'report.json').read_text())['areas']['output']['depth29_pixels'])==12*4**29-1
 a.write_text('29/');o,z=cli('intersection',a,b,'empty');z.check_returncode();assert MOC.from_fits(o/'footprint.fits').empty()
 print('full space minus final order-29 cell, empty intersection: pass')
 # Natural interoperability test: default serialization by the external library.
 f=t/'mocpy.fits'; A.save(f,format='fits')
 print('MOCPy default FITS ORDERING',fits.getheader(f,1)['ORDERING'])
 o,z=cli('intersection',f,b,'foreign');print('read third-party default',z.returncode,z.stderr.strip())
 # An input with a truncated extension: the mission data are gone, the primary HDU is intact.
 bad=t/'truncated.fits';bad.write_bytes(f.read_bytes()[:2880])
 o,z=cli('union',bad,b,'bad');assert z.returncode==2 and not o.exists()
 print('truncated FITS rejected without publishing')
 # Observe the public CLI while exporting the real union; create an empty destination
 # only after its staging directory appears, representing a second user's reservation.
 import time
 dest=t/'reserved'
 proc=sp.Popen([sys.executable,'-B',snap/'moc.py','union',src/'P-GALEXGR6-AIS-FUV.fits',src/'P-SDSS9-r.fits','--format','both','--out',dest],stdout=sp.PIPE,stderr=sp.PIPE)
 while not list(t.glob('.moc-*')) and proc.poll() is None:
  time.sleep(.001)
 if not dest.exists() and proc.poll() is None:
  dest.mkdir()
  inode=dest.stat().st_ino;stdout,stderr=proc.communicate()
  print('concurrent empty target existed before publish:',True,'exit',proc.returncode,'initial/final inode equal',inode==dest.stat().st_ino)
 else:
  proc.communicate();print('concurrent probe missed timing window')
