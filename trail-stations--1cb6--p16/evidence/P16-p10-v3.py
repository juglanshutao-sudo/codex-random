from pathlib import Path
import math,csv,subprocess,sys,tempfile
root=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 path=Path(tmp); d=math.pi*6371008.8/180
 src=path/'input.gpx'
 pts=[0,0,3/d,3/d,8/d]
 src.write_text('<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" creator="probe"><trk><trkseg>'+''.join(f'<trkpt lat="0" lon="{x}"/>' for x in pts)+'</trkseg></trk></gpx>')
 for spacing,offset,want in [(2,1,[1,3,5,7]),(20,10,[])]:
  out=path/f'out{spacing}'
  subprocess.run([sys.executable,str(root/'trail_stations.py'),str(src),'--out',str(out),'--spacing',str(spacing),'--offset',str(offset),'--grid-only'],check=True)
  with (out/'stations.csv').open() as f: rows=list(csv.DictReader(f))
  assert [float(x['segment_m']) for x in rows]==want
  for r in rows:
   a,b,frac=int(r['source_from'])-1,int(r['source_to'])-1,float(r['fraction'])
   reconstructed=((1-frac)*pts[a]+frac*pts[b])*d
   assert abs(reconstructed-float(r['segment_m']))<1e-6
  print('grid centres and source triples',[(float(x['segment_m']), x['source_from'], x['source_to'],x['fraction']) for x in rows])
