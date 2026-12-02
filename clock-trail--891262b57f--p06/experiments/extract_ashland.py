"""Re-extract the pinned public factual subset from a locally downloaded GPX."""
import argparse
import csv
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

DIGEST = '002ff455c8454a402876b4af583c2e01fa6c2544937d5864f225d4bae20be5b7'
FIELDS = ['source_point','utc','lat','lon']


def extract(source, out):
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError('upstream file differs from pinned version')
    tracks = ET.fromstring(data).findall('{*}trk')
    lap = tracks[5]
    if lap.findtext('{*}name') != 'LAP 1':
        raise ValueError('track selector differs')
    fixes = lap.findall('{*}trkseg')[0].findall('{*}trkpt')
    root = ET.Element('gpx', version='1.1', creator='ClockTrail factual excerpt',
                      xmlns='http://www.topografix.com/GPX/1/1')
    segment = ET.SubElement(ET.SubElement(root,'trk'),'trkseg')
    held = []
    for i in range(41,58):
        p = fixes[i-1]
        time = p.findtext('{*}time')
        if i % 2:
            point = ET.SubElement(segment,'trkpt',lat=p.get('lat'),lon=p.get('lon'))
            ET.SubElement(point,'time').text = time
        else:
            held.append(dict(source_point=i,utc=time,lat=p.get('lat'),lon=p.get('lon')))
    out.mkdir(parents=True, exist_ok=True)
    ET.indent(root)
    (out/'support.gpx').write_bytes(ET.tostring(root,encoding='utf-8',xml_declaration=True)+b'\n')
    with (out/'held_positions.csv').open('w',newline='',encoding='utf-8') as stream:
        writer = csv.DictWriter(stream,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(held)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    ap.add_argument('out',type=Path)
    args = ap.parse_args()
    extract(args.source,args.out)
