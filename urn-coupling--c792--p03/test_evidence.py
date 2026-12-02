import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from audit import audit
from urn import read_cases, FIXTURES
from urn_study import experiment


class EvidenceChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / 'study'
        experiment(read_cases(FIXTURES), self.out, 32, 3, 17, True)

    def edit(self, file, mutate):
        path = self.out / file
        data = json.loads(path.read_text())
        mutate(data)
        path.write_text(json.dumps(data))

    def test_rejects_false_registered_h2(self):
        self.edit('summary.json', lambda data: data['hypotheses'].update(H2=False))
        with self.assertRaisesRegex(ValueError, 'hypotheses'):
            audit(self.out)

    def test_rejects_int_as_decision(self):
        self.edit('summary.json', lambda data: data['hypotheses'].update(H2=1))
        with self.assertRaisesRegex(ValueError, 'hypotheses'):
            audit(self.out)

    def test_rejects_impossible_flat_cell_even_after_rehash(self):
        path = self.out / 'blocks.csv.gz'
        with gzip.open(path, 'rt', newline='') as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        row = next(r for r in rows if r['case']=='flat' and r['method']=='maximal')
        counts = list(map(int, row['counts'].split()))
        self.assertGreater(counts[3], 0)
        counts[3] -= 1
        counts[1] += 1
        row['counts'] = ' '.join(map(str, counts))
        with gzip.open(path, 'wt', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.edit('manifest.json', lambda data: data.update(raw_sha256=digest))
        with self.assertRaisesRegex(ValueError, 'zero-probability'):
            audit(self.out)

    def test_rejects_seed_mismatch(self):
        self.edit('manifest.json', lambda data: data.update(seed=18))
        with self.assertRaisesRegex(ValueError, 'seed replay'):
            audit(self.out)

    def test_rejects_forged_claim_or_input(self):
        self.edit('manifest.json', lambda data: data.update(registered_fixtures=False))
        with self.assertRaisesRegex(ValueError, 'hypotheses'):
            audit(self.out)

    def test_checks_registered_design_on_request(self):
        result = subprocess.run([sys.executable, str(FIXTURES.parent.parent/'audit.py'),
                                 '--require-registered', str(self.out)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('registered design', result.stderr)
