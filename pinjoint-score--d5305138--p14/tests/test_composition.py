import copy,math,unittest
from pinjoint.templates import make_template
from pinjoint.composition import extract_clip,init_plan,set_layer,resolve_tasks,contact_schedule,compile_plan,canonical_hash,validate_plan
from pinjoint.score import interpolate,ScoreError
from pinjoint.engine import sample

class CompositionSemantics(unittest.TestCase):
    def source(self):
        s=make_template();s['tracks']['root']=[{'time':0,'value':[0,1.57]},{'time':5,'value':[0,1.57]}]
        return s

    def test_normalized_transfer_and_weight_known_answer(self):
        s=self.source();clip=extract_clip(s,0,5,['right_arm']);dest=copy.deepcopy(s)
        dest['rig']['chains']['right_arm']['lengths']=[.825,.75];dest['rig']['chains']['right_arm']['anchor']=[.37,.72]
        plan=init_plan(dest,5);plan=set_layer(plan,'reach',clip,weight=1.)
        target=interpolate(s['tracks']['targets']['right_arm'],2.5)
        expected=[.37+1.5*(target[0]-.27),1.57+.72+1.5*(target[1]-1.57-.72)]
        actual=resolve_tasks(plan,2.5)['targets']['right_arm']
        self.assertLess(math.dist(expected,actual),1e-9)
        plan=set_layer(plan,'reach',weight=.25)
        actual=resolve_tasks(plan,2.5)['targets']['right_arm'];base=dest['tracks']['targets']['right_arm'][0]['value']
        self.assertLess(math.dist(actual,[.75*b+.25*e for b,e in zip(base,expected)]),1e-9)

    def test_retime_root_hold_and_zero_weight(self):
        s=self.source();s['tracks']['root']=[{'time':0,'value':[0,1.57],'curve':'linear'},{'time':5,'value':[1,1.57]}]
        c=extract_clip(s,0,5,['root']);p=init_plan(s,7)
        p=set_layer(p,'travel',c,at=1.,duration=2.,hold=True)
        self.assertLess(math.dist(resolve_tasks(p,2)['root'],[.5,1.57]),1e-9)
        self.assertLess(math.dist(resolve_tasks(p,6)['root'],[1,1.57]),1e-9)
        p=set_layer(p,'travel',weight=0.)
        self.assertEqual(resolve_tasks(p,6)['root'],[0.,1.57])

    def test_same_rig_source_goals_and_fades(self):
        s=self.source();c=extract_clip(s,0,5,['right_arm']);p=set_layer(init_plan(s,5),'wave',c)
        for t in (0,.5,1,2.5,4.5):self.assertLess(math.dist(resolve_tasks(p,t)['targets']['right_arm'],interpolate(s['tracks']['targets']['right_arm'],t)),1e-9)
        p=set_layer(p,'wave',fade_in=1.,fade_out=1.)
        self.assertEqual(resolve_tasks(p,0)['weights']['wave'],0)
        self.assertAlmostEqual(resolve_tasks(p,.5)['weights']['wave'],.5)

    def test_contacts_reject_then_explicit_winner(self):
        s=self.source();a=extract_clip(s,0,5,['left_leg']);b=copy.deepcopy(a);b['contacts'][0]['anchor_normalized'][0]+=.5
        p=set_layer(init_plan(s,5),'first',a,contacts='import');p=set_layer(p,'second',b,contacts='import')
        with self.assertRaisesRegex(ScoreError,'ownership conflict'):contact_schedule(p)
        p['contact_policy']='later';contacts,conflicts,_=contact_schedule(p)
        self.assertTrue(conflicts);self.assertAlmostEqual(conflicts[0]['max_anchor_separation'],.825)
        self.assertEqual(conflicts[0]['selected_owner'],'second')
        self.assertEqual(next(c for c in contacts if c['chain']=='left_leg')['owner'],'second')

    def test_compiled_range_and_embedded_plan(self):
        s=self.source();p=set_layer(init_plan(s,5),'wave',extract_clip(s,0,5,['right_arm']),weight=.8,fade_in=.2,fade_out=.2)
        score,report=compile_plan(p)
        self.assertEqual(score['composition_sha256'],canonical_hash(score['composition_source']))
        full=sample(score);part=sample(score,start=1,end=2)
        self.assertEqual(full[24:48],part)
        self.assertTrue(report['audit']['checks']['fixed_bone_lengths'])
        bad=copy.deepcopy(p);bad['layers'][0]['mapping']['right_arm']='missing'
        with self.assertRaises(ScoreError):validate_plan(bad)

if __name__=='__main__':unittest.main(verbosity=2)
