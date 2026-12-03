"""Verify the map → evidence-based part selection → rerun process and two real events."""
import csv
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(routes, events, out):
    subprocess.run([sys.executable, str(ROOT/'locate.py'), str(routes), str(events), str(out)], check=True)
    def layer(name):
        return json.loads((out/name).read_text())['features']
    with (out/'issues.csv').open() as stream:
        issues = {r['event_id']: r for r in csv.DictReader(stream)}
    return {f['id']: f for f in layer('events.geojson')}, layer('route-parts.geojson'), issues


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    table = work/'inspections.csv'
    base = ROOT/'tests/review-cases/routes.csv'
    table.write_text('id,route,type,from_m,to_m,part_hint\ninspection,separate,line,1,2,\n')
    before, parts, issues = run(base, table, work/'original')
    assert not before and issues['inspection']['status'] == 'ambiguous_parts'
    candidates = json.loads(issues['inspection']['candidate_parts'])
    assert candidates == ['A','B']
    parts_on_map = [p for p in parts if p['properties']['route']=='separate']
    assert [p['properties']['part'] for p in parts_on_map] == candidates
    assert parts_on_map[1]['geometry']['coordinates'] == [[0.1001,0],[0.1001,1]]
    table.write_text('id,route,type,from_m,to_m,part_hint\ninspection,separate,line,1,2,B\n'
                     'wrong,separate,point,1,,Typo\nbeyond,separate,line,0,2,B\n')
    after, _, issues = run(base, table, work/'revised')
    assert after['inspection']['geometry']['coordinates'] == [[0.1001,0],[0.1001,0.25]]
    assert after['inspection']['properties']['source_spans'][0]['part']=='B'
    assert issues['wrong']['status']=='unknown_part' and 'wrong' not in after
    assert issues['beyond']['status']=='partial' and after['beyond']['properties']['missing_m']==[['0','1']]
    print('Alternate parts', candidates, 'confirmed B', after['inspection']['geometry']['coordinates'])
    features, parts, issues = run(ROOT/'samples/routes.csv', ROOT/'samples/events.csv', work/'real')
    assert len(parts)==11 and sum(p['properties']['vertices'] for p in parts)==209
    assert set(issues)=={'field-2','field-3'}
    for ident, filename in [('NWIS-1','nwis-event.json'), ('NWIS-2','chartiers-event.json')]:
        raw = json.loads((ROOT/'samples/source'/filename).read_text())
        x, y = features[ident]['geometry']['coordinates']
        ref = raw['geometry']
        separation = math.hypot((x-ref['x'])*111100*math.cos(math.radians(y)), (y-ref['y'])*111100)
        assert separation < 0.1
        print(ident, 'located', (x,y), 'published comparison (approx m)', round(separation,5))
