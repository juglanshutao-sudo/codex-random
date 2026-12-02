"""Exercise the shipped entry point and reopen all of its output tables."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        routes = path/'route.csv'
        events = path/'event.csv'
        routes.write_text("""route,part,seq,lon,lat,m
r,a,1,0,0,0
r,a,2,2,0,1
r,a,3,2,3,7
r,b,1,6,3,12
r,b,2,5,3,10
p,a,1,0,0,2
p,a,2,1,0,2
p,a,3,2,0,3
d,a,1,0,0,1
d,a,2,2,0,3
d,b,1,0,2,1
d,b,2,2,2,3
g,a,1,0,0,0
g,a,2,1,0,2
g,a,3,,,
g,a,4,3,0,4
g,a,5,4,0,6
""")
        events.write_text("""id,route,type,from_m,to_m
p1,r,point,4,
l1,r,line,4,0.5
l2,r,line,1,11
l3,r,line,11,1
p2,p,point,2,
p3,r,point,2.5,
p4,r,point,1,
p5,d,point,2,
p6,r,point,8,
p7,r,point,NaN,
l4,g,line,1,5
l5,d,line,0,3
p8,z,point,3,
""")
        cmd = [sys.executable,str(ROOT/'locate.py'),str(routes),str(events),str(path/'out')]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(result.stdout.strip())
        out = path/'out'
        features = {f['id']:f for f in json.loads((out/'events.geojson').read_text())['features']}
        def coords(i):
            return features[i]['geometry']['coordinates']
        assert coords('p1') == [2,1.5]
        assert coords('l1') == [[2,1.5],[2,0],[1,0]]
        assert coords('l2') == [[[2,0],[2,3]],[[5,3],[5.5,3]]]
        assert coords('l3') == [line[::-1] for line in coords('l2')[::-1]]
        assert coords('p3') == [2,.75] and coords('p4') == [2,0]
        assert coords('l4') == [[[.5,0],[1,0]],[[3,0],[3.5,0]]]
        with (out/'issues.csv').open() as stream:
            statuses = {r['event_id']:r['status'] for r in csv.DictReader(stream)}
        assert statuses == dict(l2='partial',l3='partial',p2='ambiguous_plateau',p5='ambiguous_parts',
                                p6='outside',p7='invalid_event',l4='partial',l5='ambiguous_parts',p8='unknown_route')
        assert json.loads(json.dumps(features['l3']['properties']['missing_m'])) == [['7','10']]
        # Guard against overwriting an opened deliverable.
        assert subprocess.run(cmd, capture_output=True).returncode == 2
        # A corrupted input ends the whole run before publication.
        routes.write_text(routes.read_text() + 'r,a,2,1,1,8\n')
        cmd[-1] = str(path/'failed')
        assert subprocess.run(cmd, capture_output=True).returncode == 2 and not Path(cmd[-1]).exists()
        print('PASS interpolation, interior vertices, forward/reverse, gaps, missing M, plateau, multiple candidates, bounds, invalid input, overwrite guard')

if __name__ == '__main__':
    main()
