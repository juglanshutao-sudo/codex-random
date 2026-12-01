from pathlib import Path
import csv, math, subprocess, tempfile, sys, xml.etree.ElementTree as ET
source=Path(sys.argv[1]).resolve()
ns='http://www.topografix.com/GPX/1/1'; head=f'<gpx xmlns="{ns}" version="1.1" creator="review">'
def export(f,out,d,mode='segment'):
 r=subprocess.run([sys.executable,str(source/'trail_stations.py'),str(f),'--spacing',str(d),'--mode',mode,'--out',str(out)],capture_output=True,text=True)
 assert r.returncode==0,r.stderr
 with (out/'stations.csv').open() as stream: rows=list(csv.DictReader(stream))
 return rows,ET.parse(out/'stations.gpx').getroot()
D=math.pi*6371008.8/180
with tempfile.TemporaryDirectory() as path:
 p=Path(path)
 g=ET.parse(source/'examples/stone-mountain.gpx')
 points=[(math.radians(float(pt.get('lat'))),math.radians(float(pt.get('lon')))) for pt in g.findall('.//{*}trkpt')]
 length=0
 for (a,b),(c,d) in zip(points,points[1:]):
  length+=12742017.6*math.asin(math.sqrt(math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2))
 rows,out=export(source/'examples/stone-mountain.gpx',p/'stone',31)
 assert len(rows)==math.ceil(length/31)+1 and len(out.findall('.//{*}trkpt'))==len(points) and abs(float(rows[-1]['segment_m'])-length)<.000001
 print('real points',len(points),'length',round(length,6),'spacing31 stations',len(rows))
 r2,o2=export(p/'stone/stations.gpx',p/'again',200)
 names=[w.findtext('{*}name') for w in o2.findall('{*}wpt')]
 print('resample saved GPX:',sum(names.count(r['id'])>1 for r in r2),'ambiguous CSV IDs of',len(r2))
 delta=.0025/D
 (p/'small.gpx').write_text(head+f'<trk><trkseg><trkpt lat="0" lon="0"/><trkpt lat="0" lon="{delta}"/></trkseg><trkseg/><trkseg><trkpt lat="0" lon="170"/><trkpt lat="0" lon="170"/></trkseg></trk></gpx>')
 rows,out=export(p/'small.gpx',p/'small',.001,'cumulative')
 print('2.5mm+empty+stationary:',[(r['segment_m'],r['boundary'],r['on_grid']) for r in rows])
 assert len(rows)==5 and rows[-1]['boundary']=='both'
 (p/'mer.gpx').write_text(head+'<trk><trkseg><trkpt lat="0" lon="-179"/><trkpt lat="0" lon="179"/></trkseg></trk></gpx>')
 rows,out=export(p/'mer.gpx',p/'mer',.5*D)
 assert [float(r['lon']) for r in rows]==[-179,-179.5,-180,179.5,179]
 print('westward date line', [r['lon'] for r in rows])
 (p/'bounds.gpx').write_text(head+'<metadata><bounds minlat="70" maxlat="70" minlon="-45" maxlon="45"/></metadata><trk><trkseg><trkpt lat="70" lon="-45"/><trkpt lat="70" lon="45"/></trkseg></trk></gpx>')
 rows,out=export(p/'bounds.gpx',p/'bounds',100000)
 b=out.find('{*}metadata/{*}bounds')
 print('high-lat bound',b.get('maxlat') if b is not None else 'omitted','maximum generated latitude',max(float(r['lat']) for r in rows))
