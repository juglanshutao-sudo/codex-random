import csv
from datetime import date
from pathlib import Path
import tempfile
import unittest

from binround import encode_report, plan


class Timeline(unittest.TestCase):
    def test_masked_shortage_and_net_same_day(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            policy = base/'bins.csv'
            movements = base/'movements.csv'
            policy.write_text('bin,sku,supplier,issue_unit,pack_unit,pack_size,min_packs,on_hand,minimum,target\nA,N,S,ea,box,4,0,3,4,8\n')
            movements.write_text('ref,bin,sku,kind,status,due,quantity,unit\nr,A,N,reservation,firm,2026-12-02,8,ea\np,A,N,receipt,firm,2026-12-05,12,ea\n')
            result = plan(policy,movements,date(2026,12,7))
            row, = result['lines']
            self.assertEqual((row['available'],row['decision'],row['lowest_projected_balance'],
                              row['first_negative_close']),('7','hold','-5','2026-12-02'))
            csvrow, = csv.DictReader(encode_report(result,'csv').splitlines())
            self.assertEqual(csvrow['snapshot_id'],result['snapshot_id'])
            movements.write_text(movements.read_text().replace('2026-12-05','2026-12-02'))
            amended = plan(policy,movements,date(2026,12,7))
            self.assertFalse(amended['lines'][0]['first_negative_close'])
            self.assertNotEqual(amended['snapshot_id'],result['snapshot_id'])
            self.assertEqual(amended['daily_balances'][0]['references'],['p','r'])
