import copy
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from interlock_forge.checkpoint import encode_checkpoint
from interlock_forge.model import load_recipe,make_recipe,revised
from interlock_forge.search import SearchSession,CheckpointError
from interlock_forge.validator import validate_trace
from tests.graph_oracle import enumerate_graph

ROOT=Path(__file__).resolve().parents[1]
def recipe(slug):return load_recipe(ROOT/'examples'/f'{slug}.json')


class IndependentGraphTests(unittest.TestCase):
    def assert_graph(self,r,**config):
        oracle=enumerate_graph(r,**config)
        limits={('max_depth' if k=='depth_limit' else k):v for k,v in config.items() if k!='first_only'}
        run=SearchSession(r,mode='first' if config.get('first_only') else 'full',**limits);result=run.run();task=run.tasks[0]
        observed=[(row[0],tuple(tuple(row[1][k:k+3]) for k in range(0,len(row[1]),3))) for row in task.nodes]
        self.assertEqual(result['status'],oracle['status']);self.assertEqual(observed,oracle['states']);self.assertEqual(task.expanded_ids,oracle['expanded_order']);self.assertEqual(result['moves'],oracle['moves'])
        self.assertEqual(task.work['candidate_queries'],oracle['candidate_queries']);self.assertEqual(task.work['admissions'],oracle['admissions']);self.assertEqual(task.work['units'],oracle['work_units'])
        self.assertEqual([row[4] for row in task.nodes],oracle['depths'])
        for row,parent in zip(task.nodes[1:],oracle['parents'][1:]):self.assertEqual(row[2],parent[0])
    def test_independent_known_small_graphs(self):
        self.assert_graph(make_recipe({'A':[(0,0,0)],'B':[(1,0,0)]}),radius=1,depth_limit=4)
        self.assert_graph(make_recipe({'A':[(0,0,0),(0,1,0)],'B':[(1,0,0)],'C':[(1,1,0)]}),radius=1,depth_limit=5)
    def test_strict_apprentice_discovery_matches_oracle(self):self.assert_graph(recipe('apprentice'))
    def test_group_required_full_graph_matches_oracle(self):self.assert_graph(recipe('paired-slide'))
    def test_levels_one_two_three_match_independent_graphs(self):
        for slug,level in [('apprentice',1),('paired-slide',2),('changed-key',3)]:
            with self.subTest(slug=slug):
                self.assert_graph(recipe(slug),first_only=True)
                self.assertEqual(len(enumerate_graph(recipe(slug),first_only=True)['moves']),level)


class SplitSearchTests(unittest.TestCase):
    def test_split_complete_analysis_matches_all_original_designs(self):
        for slug in ('apprentice','paired-slide','changed-key'):
            with self.subTest(slug=slug):
                r=recipe(slug);mono=SearchSession(r,max_seconds=120);expected=mono.run();split=SearchSession(r,max_seconds=120)
                with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
                    path=Path(tmp)/'search.gz'
                    for size in (0,1,2,17,997,5000,50000,200000):
                        actual=split.run(pause_after=size)
                        split.save(path);split=SearchSession.load(path,r)
                        if actual['finished']:break
                    self.assertTrue(actual['finished'])
                self.assertEqual(split.logical_state(),mono.logical_state());self.assertEqual(actual['moves'],expected['moves']);self.assertEqual(actual['first_release'],expected['first_release']);self.assertTrue(validate_trace(r,actual)['valid'])
                self.assertGreater(split.runtime['checkpoint_loads'],0);self.assertEqual(split.runtime['geometry_rebuilds'],split.runtime['checkpoint_loads']+1)
    def test_full_done_first_pending_is_still_unknown(self):
        r=recipe('apprentice');mono=SearchSession(r);mono.run();units=mono.tasks[0].work['units'];session=SearchSession(r)
        result=session.run(pause_after=units);self.assertEqual(result['status'],'unknown');self.assertEqual(result['active_phase'],'first_release');self.assertEqual(result['search_tasks'][0]['status'],'solved');self.assertEqual(result['moves'],[])
        result=session.run();self.assertEqual(result['status'],'solved');self.assertEqual(session.logical_state(),mono.logical_state())
    def test_node_and_work_allowance_additions_do_not_reset_counts(self):
        r=recipe('paired-slide');session=SearchSession(r,max_nodes=1,max_work=1);first=session.run();self.assertEqual(first['reason'],'work_budget');self.assertEqual(session.work_units,1)
        session.extend(add_work=99999);second=session.run();self.assertEqual(second['reason'],'node_budget');self.assertEqual(session.tasks[0].work['expanded'],1);self.assertGreater(session.work_units,1)
        session.extend(add_nodes=49999);self.assertEqual(session.run()['status'],'solved');mono=SearchSession(r,max_work=100000);mono.run();self.assertEqual(session.logical_state(),mono.logical_state())
    def test_cumulative_time_budget_and_zero_work(self):
        r=recipe('paired-slide');session=SearchSession(r,max_seconds=1e-12);result=session.run();self.assertEqual(result['reason'],'time_budget');self.assertEqual(session.work_units,0);used=session.elapsed_search_seconds
        session.extend(add_seconds=30);self.assertEqual(session.run()['status'],'solved');self.assertGreaterEqual(session.elapsed_search_seconds,used)
        self.assertEqual(SearchSession(r,max_work=0).run()['reason'],'work_budget')
    def test_bounded_exhaustion_remains_unknown_and_finished(self):
        r=recipe('paired-slide')
        for limits in ({'radius':0},{'max_depth':1},{'max_group':1}):
            with self.subTest(limits=limits):
                session=SearchSession(r,**limits);result=session.run();self.assertTrue(result['finished']);self.assertEqual(result['status'],'unknown');self.assertEqual(result['reason'],'frontier_exhausted');old=session.logical_state();units=session.work_units
                session.extend(add_nodes=100,add_work=10000);session.run();self.assertEqual(session.logical_state(),old);self.assertEqual(session.work_units,units)
    def test_completed_resume_and_duplicate_branch_are_idempotent(self):
        r=recipe('paired-slide');session=SearchSession(r);session.run(pause_after=101)
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            path=Path(tmp)/'a.gz';session.save(path);a=SearchSession.load(path,r);b=SearchSession.load(path,r);a.run();b.run();self.assertEqual(a.logical_state(),b.logical_state())
            a.save(path);finished=SearchSession.load(path,r);before=finished.logical_state();time_before=finished.elapsed_search_seconds;finished.run();self.assertEqual(finished.logical_state(),before);self.assertEqual(finished.elapsed_search_seconds,time_before)
    def test_stale_writer_cannot_overwrite_an_advanced_checkpoint(self):
        r=recipe('paired-slide');session=SearchSession(r);session.run(pause_after=1)
        with tempfile.TemporaryDirectory(dir=ROOT/'evidence') as tmp:
            path=Path(tmp)/'a.gz';session.save(path);a=SearchSession.load(path,r);b=SearchSession.load(path,r);a.run(pause_after=2);a.save(path);old=path.read_bytes();b.run(pause_after=3)
            with self.assertRaisesRegex(CheckpointError,'changed since loading'):b.save(path)
            self.assertEqual(path.read_bytes(),old);b.save(Path(tmp)/'branch.gz')


class CheckpointValidationTests(unittest.TestCase):
    def setUp(self):
        self.r=recipe('paired-slide');self.session=SearchSession(self.r);self.session.run(pause_after=151)
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'evidence');self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'a.gz';self.session.save(self.path)
    def reject_body(self,change):
        body=copy.deepcopy(self.session.payload());change(body);data,_=encode_checkpoint(body);path=Path(self.tmp.name)/'tampered.gz';path.write_bytes(data)
        with self.assertRaises(ValueError):SearchSession.load(path,self.r)
        self.assertEqual(path.read_bytes(),data)
    def test_wrong_recipe_and_problem_configuration(self):
        changed=revised(self.r,lambda r:r['manufacturing'].update(inset_mm=.16),'changed tolerance')
        with self.assertRaisesRegex(ValueError,'fingerprint'):SearchSession.load(self.path,changed)
        with self.assertRaisesRegex(ValueError,'configuration'):SearchSession.load(self.path,self.r,expected_config={'radius':7})
        with self.assertRaises(ValueError):SearchSession.load(self.path,self.r,max_raw_bytes=10)
    def test_truncation_checksum_and_format_versions(self):
        data=self.path.read_bytes();bad=Path(self.tmp.name)/'bad.gz'
        for truncated in (data[:1],data[:-5]):
            bad.write_bytes(truncated)
            with self.assertRaises(ValueError):SearchSession.load(bad,self.r)
        envelope=json.loads(gzip.decompress(data));envelope['body']['limits']['max_nodes']+=1;bad.write_bytes(gzip.compress(json.dumps(envelope).encode(),mtime=0))
        with self.assertRaisesRegex(ValueError,'checksum'):SearchSession.load(bad,self.r)
        envelope=json.loads(gzip.decompress(data));envelope['format_version']=999;bad.write_bytes(gzip.compress(json.dumps(envelope).encode(),mtime=0))
        with self.assertRaisesRegex(ValueError,'version'):SearchSession.load(bad,self.r)
        self.reject_body(lambda b:b.update(software_version='0.0.0'));self.reject_body(lambda b:b.update(engine_version='different-order'))
    def test_resealed_structural_damage_is_rejected(self):
        self.reject_body(lambda b:b['tasks'][0]['nodes'][1].__setitem__(2,1))
        self.reject_body(lambda b:b['tasks'][0]['nodes'].append(copy.deepcopy(b['tasks'][0]['nodes'][1])))
        self.reject_body(lambda b:b['tasks'][0]['queue'].clear())
        self.reject_body(lambda b:b['tasks'][0]['current'].__setitem__('cursor',99999))
        self.reject_body(lambda b:b['tasks'][0]['work'].__setitem__('candidate_queries',0))
    def test_bool_and_nonfinite_values_are_not_integer_state(self):
        self.reject_body(lambda b:b['tasks'][0]['nodes'][0].__setitem__(2,-1.0))
        self.reject_body(lambda b:b['tasks'][0]['queue'].__setitem__(0,True))
        self.reject_body(lambda b:b['tasks'][0]['expanded_ids'].__setitem__(0,False))
        self.reject_body(lambda b:b['initial'].__setitem__('single_moves',False))
        self.reject_body(lambda b:b['tasks'][0]['current'].__setitem__('required',False))
        self.reject_body(lambda b:b['tasks'][0]['current']['candidates'][0].__setitem__(0,False))
        with self.assertRaises(ValueError):SearchSession.load(self.path,self.r,expected_config={'max_group':True})
        envelope=json.loads(gzip.decompress(self.path.read_bytes()));envelope['body']['elapsed_search_seconds']=float('nan');path=Path(self.tmp.name)/'nan.gz';path.write_bytes(gzip.compress(json.dumps(envelope).encode(),mtime=0))
        with self.assertRaises(ValueError):SearchSession.load(path,self.r)
    def test_gzip_is_normalized_and_input_snapshot_is_read_only(self):
        before=self.path.read_bytes();self.assertEqual(before[4:8],b'\0'*4);self.assertEqual(before[3]&8,0)
        SearchSession.load(self.path,self.r);self.assertEqual(before,self.path.read_bytes())


if __name__=='__main__':unittest.main()
