import itertools
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path
from feed import Feed
from service_delta import compare

class OriginTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.old = Path(__file__).resolve().parents[1]/'examples'/'before'
        self.new = Path(temp.name)/'new'
        shutil.copytree(self.old, self.new)
        self.times = self.new/'stop_times.txt'
        self.day = date(2026,12,24)

    def test_duplicate_keys_at_any_position(self):
        header, later, first, *rest = self.times.read_text().splitlines()
        for perm in set(itertools.permutations([later,later,first])):
            self.times.write_text('\n'.join([header,*perm,*rest])+'\n')
            with self.assertRaisesRegex(ValueError,'duplicate.*stop_sequence'):
                Feed(self.new)

    def test_origin_change_and_missing_origin(self):
        raw=self.times.read_text()
        for stop in ['W','']:
            self.times.write_text(raw.replace('07:30:00,Q,2','07:30:00,'+stop+',2'))
            old,new=Feed(self.old),Feed(self.new)
            self.assertEqual(compare(old,new,self.day,self.day)['changes'],[])
            strict=compare(old,new,self.day,self.day,by_origin=True)
            if stop:
                self.assertEqual([(r['action'], r['first_stop']) for r in strict['changes']],
                                 [('removed','Q'),('added','W')])
            else:
                self.assertFalse(strict['fully_comparable'])
                self.assertTrue(any('stop_id' in i['reason'] for i in strict['issues']))
