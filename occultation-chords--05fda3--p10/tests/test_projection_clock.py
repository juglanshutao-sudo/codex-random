import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from chords import assess, load_event, roots
from clock_profile import group_profile, load_groups, remaining
from projection_compare import alternatives, compare


def read_case(filename):
    return json.loads((ROOT/'examples'/filename).read_text())


def inside(x,intervals):
    return any((x>a or (x==a and left)) and (x<b or (x==b and right))
               for a,b,left,right in intervals)


class GeometryAndTimingTests(unittest.TestCase):
    def setUp(self):
        self.stations=load_event(read_case('clock-lab.json'))[1]

    def test_records_share_one_clock(self):
        st=self.stations[0].copy()
        st.update(obs=[-1,1],err=[0,0])
        # Ingress alone wants -1 s; egress alone wants +1 s.
        got=group_profile([st],(0,0,2,1,0),(-2,2))
        self.assertEqual(got['allowed'],[])
        self.assertEqual(got['reason'],'incompatible contact intervals')

    def test_two_frames_block_complementary_halves(self):
        st=self.stations[1].copy()
        st.update(frames=[(-.5,0),(0,.5)],ends=[0,.5],threshold=.5)
        model=(0,0,.5,.5,0)
        self.assertEqual(group_profile([st],model,(-.5,.5))['allowed'],[])
        for i in (0,1):
            single=st.copy();single.update(frames=[st['frames'][i]],ends=[st['ends'][i]])
            self.assertTrue(group_profile([single],model,(-.5,.5))['allowed'])

    def test_closed_exclusions_open_survivor_and_singleton(self):
        self.assertEqual(remaining(-3,3,[(-1.75,1.75)]),[[-3,-1.75,True,False],[1.75,3,False,True]])
        self.assertEqual(remaining(-3,3,[(0,0)]),[[-3,0,True,False],[0,3,False,True]])
        self.assertEqual(remaining(1,1,[]),[[1,1,True,True]])
        self.assertEqual(remaining(1,1,[(0,1)]),[])
        self.assertEqual(remaining(-3,3,[(-3,0),(0,2),(1,3)]),[])

    def test_direct_overlap_on_grid_and_all_boundaries(self):
        through=0
        for a in (1,2,3,4):
            m=(0,0,a,1,0)
            got=group_profile(self.stations,m,(-3,3))
            checks={k/32 for k in range(-96,97)}
            for _,_,lo,hi in got['contacts']+got['frames']:
                checks.update([lo,hi,math.nextafter(lo,-math.inf),math.nextafter(hi,math.inf)])
            for t in sorted(checks):
                if t< -3 or t>3:continue
                positive=all(lo<=t<=hi for _,_,lo,hi in got['contacts'])
                # The critical values and the 1/32 s grid are binary-exact here.
                # For neighbouring binary64 values analytic comparisons avoid cancellation.
                if t*32!=round(t*32):continue
                overlap=max(0,min(a,.25+t)-max(-a,-.25+t))
                self.assertEqual(inside(t,got['allowed']),positive and overlap<.5)
                through+=1
            self.assertEqual(inside(0,got['allowed']),all(not assess(s,m) for s in self.stations))
        self.assertGreaterEqual(through,772)

    def test_invalid_duplicate_clock_and_reversed_prior(self):
        cfg=read_case('clock-lab-groups.json')
        cfg['groups'].append({'clock':'second','records':['exposure'],'delta_s':[0,0]})
        with self.assertRaisesRegex(ValueError,'twice'):load_groups(cfg,self.stations)
        cfg['groups']=cfg['groups'][:1];cfg['groups'][0]['delta_s']=[2,-2]
        with self.assertRaisesRegex(ValueError,'reversed'):load_groups(cfg,self.stations)

    def test_published_contact_calibration_and_membership(self):
        raw=read_case('chariklo.json')
        with (ROOT/'examples/sora-contacts.csv').open() as f:
            contacts={r['station']:r for r in csv.DictReader(f)}
        axes,old,new,res=alternatives(raw,contacts)
        for _,_,df,dg,along,cross in res:
            self.assertAlmostEqual(df*df+dg*dg,along*along+cross*cross)
        self.assertEqual(old[-1],new[-1])
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t);results=compare(raw,contacts,folder,[1,3])
            self.assertEqual([results['3'][k] for k in ('both','long_only','local_only')],[1054,277,351])
            self.assertEqual([results['1'][k] for k in ('both','long_only','local_only')],[1,5,3])
            with (folder/'membership.tsv').open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
            self.assertEqual(len(rows),1691)
            self.assertTrue(all(r['local_exclusion'] for r in rows if r['membership']=='long_only'))

if __name__=='__main__':unittest.main()
