"""Fresh-process contracts for authoring, budgets, signals and safe recovery."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from interlock_forge.model import load_recipe
from interlock_forge.search import SearchSession

ROOT=Path(__file__).resolve().parents[1]


class ResumeCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'evidence');self.addCleanup(self.tmp.cleanup)
        self.work=Path(self.tmp.name);self.recipe=self.work/'recipe.json';self.checkpoint=self.work/'search.gz'
    def cli(self,*args,code=0):
        run=subprocess.run([sys.executable,'-m','interlock_forge',*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=40)
        self.assertEqual(run.returncode,code,run.stdout+'\n'+run.stderr)
        return run
    def init(self,preset='paired-slide'):
        self.cli('init',self.recipe,'--preset',preset)
    def test_custom_edit_budget_pause_new_process_resume_validate(self):
        source=self.work/'source.json';self.cli('init',source,'--preset','paired-slide')
        self.cli('revise',source,self.recipe,'--first-key','B','--min-level','3','--title','Resume workshop study')
        self.cli('edit',self.recipe,'--transfer','0,0,0','D','C','--pitch','10','--inset','.15')
        out=self.work/'solution.json';pause=self.work/'manual.gz'
        self.cli('solve',self.recipe,'-o',out,'--states','1','--checkpoint',self.checkpoint)
        first=json.loads(out.read_text());self.assertEqual(first['reason'],'state_budget');self.assertTrue(first['pending_admission'])
        original=self.checkpoint.read_bytes()
        self.cli('resume',self.recipe,self.checkpoint,'-o',out,'--checkpoint-out',pause,'--add-states','99999','--pause-after','1')
        second=json.loads(out.read_text());self.assertEqual(second['reason'],'manual_pause');self.assertEqual(second['session_work_units'],first['session_work_units']+1);self.assertEqual(original,self.checkpoint.read_bytes())
        self.cli('resume',self.recipe,pause,'-o',out,'--add-seconds','30')
        result=json.loads(out.read_text());self.assertEqual(result['status'],'solved');self.assertEqual(result['first_release']['minimum_level'],3);self.assertTrue(result['targets_met'])
        self.cli('validate',self.recipe,out)
        mono=self.work/'continuous.json';self.cli('solve',self.recipe,'-o',mono,'--seconds','60')
        expected=json.loads(mono.read_text());self.assertEqual(result['moves'],expected['moves']);self.assertEqual(result['search_tasks'],expected['search_tasks']);self.assertEqual(result['session_work_units'],expected['session_work_units'])
        saved=pause.read_bytes();info=json.loads(self.cli('checkpoint-info',pause).stdout);self.assertTrue(info['finished']);self.assertEqual(saved,pause.read_bytes())
    def test_resume_cannot_write_solution_over_input_checkpoint(self):
        self.init();self.cli('solve',self.recipe,'--checkpoint',self.checkpoint,'--pause-after','1')
        saved=self.checkpoint.read_bytes();branch=self.work/'branch.gz'
        self.cli('resume',self.recipe,self.checkpoint,'--checkpoint-out',branch,'-o',self.checkpoint,'--pause-after','1',code=2)
        self.assertEqual(saved,self.checkpoint.read_bytes());self.assertFalse(branch.exists())
    def test_recipe_and_configuration_changes_reject_without_mutation(self):
        self.init();self.cli('solve',self.recipe,'--checkpoint',self.checkpoint,'--pause-after','11')
        saved=self.checkpoint.read_bytes()
        self.cli('resume',self.recipe,self.checkpoint,'--radius','7',code=2)
        self.assertEqual(saved,self.checkpoint.read_bytes())
        self.cli('edit',self.recipe,'--inset','.15')
        self.cli('resume',self.recipe,self.checkpoint,code=2)
        self.assertEqual(saved,self.checkpoint.read_bytes())
    def test_pause_requires_checkpoint_and_budget_additions_are_nonnegative(self):
        self.init();before=self.recipe.read_bytes()
        self.cli('solve',self.recipe,'--pause-after','1',code=2);self.assertEqual(before,self.recipe.read_bytes())
        self.cli('solve',self.recipe,'--checkpoint',self.checkpoint,'--work','0')
        saved=self.checkpoint.read_bytes();self.cli('resume',self.recipe,self.checkpoint,'--add-work','-1',code=2);self.assertEqual(saved,self.checkpoint.read_bytes())
    @unittest.skipUnless(os.name=='posix','POSIX signal contract')
    def test_actual_sigint_and_sigterm_save_resumable_frontiers(self):
        self.init('changed-key');r=load_recipe(self.recipe);mono=SearchSession(r,max_seconds=120);expected=mono.run()
        for number in (signal.SIGINT,signal.SIGTERM):
            with self.subTest(signal=number.name):
                path=self.work/(number.name+'.gz');out=self.work/(number.name+'.json')
                proc=subprocess.Popen([sys.executable,'-m','interlock_forge','solve',str(self.recipe),'--checkpoint',str(path),'-o',str(out),'--seconds','120'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                try:
                    ready=proc.stdout.readline();self.assertIn('Search ready',ready)
                    # A short interval permits actual candidate work after the ready barrier.
                    time.sleep(.02);proc.send_signal(number);stdout,stderr=proc.communicate(timeout=30)
                    self.assertEqual(proc.returncode,0,ready+stdout+stderr)
                finally:
                    if proc.poll() is None:proc.kill();proc.communicate()
                stopped=json.loads(out.read_text());self.assertEqual(stopped['reason'],'interrupt_pause');self.assertEqual(stopped['pause_signal'],number.name);self.assertGreater(stopped['session_work_units'],0)
                self.cli('resume',self.recipe,path,'-o',out)
                done=json.loads(out.read_text());self.assertEqual(done['moves'],expected['moves']);self.assertEqual(done['search_tasks'],expected['search_tasks']);self.assertTrue(done['validation']['valid'])


if __name__=='__main__':unittest.main()
