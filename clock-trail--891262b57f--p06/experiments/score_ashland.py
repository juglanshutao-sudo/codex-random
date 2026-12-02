"""Score the exported GeoJSON at times of recorded and deliberately hidden GPS fixes."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
import xml.etree.ElementTree as ET


def distance(a, b):
    lat1, lon1 = map(math.radians,a)
    lat2, lon2 = map(math.radians,b)
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 2*6371008.8*math.asin(math.sqrt(min(h,1)))


def score(fixture, output):
    with (fixture/'held_positions.csv').open() as stream:
        held = list(csv.DictReader(stream))
    points = ET.parse(fixture/'support.gpx').findall('.//{*}trkpt')
    support = {p.findtext('{*}time'):(float(p.get('lat')),float(p.get('lon'))) for p in points}
    features = json.loads((output/'positions.geojson').read_bytes())['features']
    positions = {f['properties']['source_point']:f for f in features}
    matches = []
    for row in held:
        if row['utc'] in support:
            raise ValueError('reference time was reused in support.gpx')
        f = positions[row['source_point']]
        prop = f['properties']
        if prop['corrected_utc'] != row['utc']:
            raise ValueError('reference and assigned photo times differ')
        truth = float(row['lat']),float(row['lon'])
        lon,lat = f['geometry']['coordinates']
        previous = support[prop['left_utc']]
        matches.append(dict(source_point=int(row['source_point']), utc=row['utc'],
                            predicted_lat=lat,predicted_lon=lon,
                            reference_lat=truth[0],reference_lon=truth[1],
                            interpolated_error_m=round(distance((lat,lon),truth),3),
                            previous_fix_error_m=round(distance(previous,truth),3)))
    errors = [r['interpolated_error_m'] for r in matches]
    baseline = [r['previous_fix_error_m'] for r in matches]
    return dict(n=len(matches), median_error_m=round(median(errors),3),max_error_m=max(errors),
                previous_fix_median_error_m=round(median(baseline),3),reference='recorded GPX fixes',
                matches=matches)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('export',type=Path)
    ap.add_argument('--fixture',type=Path,default=Path(__file__).resolve().parents[1]/'samples'/'ashland')
    args = ap.parse_args()
    print(json.dumps(score(args.fixture,args.export),indent=2))
