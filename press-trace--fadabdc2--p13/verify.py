"""Run a fresh packet compile, exact examples, schema failures and an independent oracle."""
from copy import deepcopy
from fractions import Fraction as F
import json
from math import dist
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from blocking import load_score, nearest

ROOT = Path(__file__).resolve().parent


def cli(*args, ok=True):
    run = subprocess.run([sys.executable, "-B", str(ROOT/"press_trace.py"), *map(str,args)],
                         capture_output=True, text=True)
    assert (run.returncode == 0) == ok, (run.returncode,run.stderr)
    if not ok:
        assert "Traceback" not in run.stderr, run.stderr
    return run


def track(*steps):
    return [(F(t),(F(x),F(y))) for t,x,y in steps]


def independent_point(route, count):
    for (s,a),(t,b) in zip(route,route[1:]):
        if count <= float(t):
            w = (count-float(s))/float(t-s)
            return [(1-w)*float(x) + w*float(y) for x,y in zip(a,b)]
    raise AssertionError(count)


def oracle(a,b):
    cuts = sorted({float(t) for t,_ in a+b})
    best = float("inf")
    for s,t in zip(cuts,cuts[1:]):
        def gap(c):
            return dist(independent_point(a,c),independent_point(b,c))
        lo, hi = s,t
        for _ in range(64):
            left,right = (2*lo+hi)/3,(lo+2*hi)/3
            if gap(left) < gap(right):
                hi = right
            else:
                lo = left
        best = min(best,gap(s),gap(t),gap((lo+hi)/2))
    return best


def main():
    a = track((0,0,1),(4,4,1))
    b = track((0,2,0),(4,2,4))
    # Their drawn lines cross. They pass the intersection at 2 and 1 respectively.
    assert nearest(a,b)[:2] == (F(1,2),F(3,2))
    assert nearest(a,track((0,0,2),(4,4,2)))[:2] == (1,0)
    assert nearest(a,track((0,4,1),(4,4,1)))[:2] == (0,4)
    rng = Random(62213)
    def generated():
        return track(*[(t,rng.randrange(11),rng.randrange(11)) for t in [0,*sorted(rng.sample(range(1,10),2)),10]])
    for _ in range(80):
        a,b = generated(),generated()
        squared,when,p,q = nearest(a,b)
        assert abs(float(squared)**.5-oracle(a,b)) < 1e-8
        assert abs(float(squared)**.5-dist(p,q)) < 1e-8
        assert dist(independent_point(a,float(when)),p) < 1e-8
    print("PASS · 80 seeded piecewise trajectories vs independent convex search • asymmetric crossing / parallel tie / boundary")
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name,expected in [('exchange',1),('exchange-reblocked',0),('circle-left',0)]:
            source = ROOT/'examples'/f'{name}.json'
            dest = root/name
            cli('compile',source,dest)
            r = json.loads((dest/'report.json').read_text())
            assert sum(t['below_pairs'] for t in r['transitions']) == expected
            assert (dest/'booklet.html').read_text().count('<svg ') == 2 + len(load_score(source).cast)
            for svg in sorted(dest.glob('*.svg')):
                doc = ET.parse(svg)
                assert doc.getroot().get('viewBox') == '0 0 1120 792'
                marker = 'AUDIENCE' if svg.name.startswith('plate-') else 'PERFORMER CALLS'
                assert marker in ''.join(doc.getroot().itertext())
            checked = ROOT/'evidence'/({'exchange':'exchange','exchange-reblocked':'reblocked','circle-left':'circle'}[name])
            for f in dest.iterdir():
                assert f.read_bytes() == (checked/f.name).read_bytes(), (name,f.name)
            cli('compile',source,dest,ok=False)
        first = json.loads((root/'exchange'/'report.json').read_text())['transitions'][0]['pairs'][0]
        assert first['exact_count'] == '7/2' and first['exact_squared_m'] == '0'
        assert first['pair'] == ['Ada','Bo']
        first = json.loads((root/'exchange-reblocked'/'report.json').read_text())['transitions'][0]['pairs'][0]
        assert first['exact_count'] == '359/109' and first['exact_squared_m'] == '225/109'
        calls = [json.loads(s) for s in cli('rehearse',ROOT/'examples/exchange.json','--step','2.5').stdout.splitlines()]
        assert [v['count'] for v in calls] == [1,3.5,6,8.5,9]
        assert calls[1]['positions_m']['Bo'] == [3.5,2]
        print("PASS · 3 reopened scores, 6 parsed stage maps + 16 performer sheets, 3 deterministic report/booklet packets and sampled rehearsal")
        source = json.loads((ROOT/'examples/exchange.json').read_text())
        work = root/'edit.json'
        def edited(mutate):
            d = deepcopy(source)
            mutate(d)
            work.write_text(json.dumps(d))
        def same_spacing(d):
            for p in d['pictures']:
                p['positions']['Ada'] = [0,0]
                p['positions']['Bo'] = [.75,0]
        edited(same_spacing)
        cli('compile',work,root/'threshold')
        threshold = json.loads((root/'threshold/report.json').read_text())['transitions'][0]['pairs'][0]
        assert threshold['distance_m'] == .75 and not threshold['below']
        for change in [lambda d:d.update(format='other'),lambda d:d.update(clearance_m=True),
                       lambda d:d['pictures'][1].update(count=0),lambda d:d['pictures'][0]['positions'].pop('Cy'),
                       lambda d:d['pictures'][0]['positions'].update(Cy=[100,0]),
                       lambda d:d['pictures'][0].update(via={'Ada':[[7,2,3]]}),
                       lambda d:d['pictures'][-1].update(via={'Ada':[[12,2,3]]}),
                       lambda d:d['pictures'][0].update(via={'Q':[[3,2,3]]})]:
            edited(change)
            cli('compile',work,root/'bad',ok=False)
            assert not (root/'bad').exists()
        work.write_text('{"format":"x","format":"y"}')
        assert 'duplicate JSON key' in cli('compile',work,root/'bad',ok=False).stderr
        print("PASS · strict threshold equality, duplicate-key handling, 8 invalid scores and no partial exports")


if __name__ == '__main__':
    main()
