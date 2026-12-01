import copy
import json
from pathlib import Path
import tempfile
import unittest

from test_temporal import ROOT, INBOX, command

BUNDLES = ROOT/'examples/bundles'
REQUEST = BUNDLES/'series-and-two-moves.ics'
CANCEL = BUNDLES/'cancel-two-occurrences.ics'


def split_envelope(data):
    header, rest = data.split(b'BEGIN:VEVENT\r\n', 1)
    bodies, footer = rest.rsplit(b'END:VEVENT\r\n', 1)
    chunks = bodies.split(b'END:VEVENT\r\nBEGIN:VEVENT\r\n')
    return [header + b'BEGIN:VEVENT\r\n' + chunk + b'END:VEVENT\r\n' + footer for chunk in chunks]


def without_provenance(report):
    ledger = copy.deepcopy(report)
    for row in ledger['events']:
        for rank in row['history']:
            for variant in rank['variants']:
                del variant['sources'], variant['components']
    return ledger


class BundleTests(unittest.TestCase):
    def test_two_atomic_bundles_equal_five_separate_files(self):
        combined = command(REQUEST, CANCEL, REQUEST)
        self.assertEqual(combined.returncode, 0, combined.stderr)
        ledger = json.loads(combined.stdout)
        master, skipped, moved, other_skip = ledger['events']
        self.assertEqual([r['decision'] for r in ledger['events']],
                         ['active', 'cancelled', 'active', 'cancelled'])
        self.assertEqual([r['summary'] for r in [master, moved]], ['Weekly critique', 'Lunchtime critique'])
        self.assertEqual(moved['recurrence_id']['value'], '20261223T100000Z')
        for row, filename, index in [(master, REQUEST, 1), (skipped, CANCEL, 1),
                                     (moved, REQUEST, 3), (other_skip, CANCEL, 2)]:
            self.assertEqual(row['history'][0]['variants'][0]['components'],
                             [{'file': str(filename), 'vevent': index}])
        self.assertEqual(skipped['history'][1]['variants'][0]['components'][0]['vevent'], 2)
        with tempfile.TemporaryDirectory() as d:
            pieces = split_envelope(REQUEST.read_bytes()) + split_envelope(CANCEL.read_bytes())
            paths = []
            for index, data in enumerate(pieces):
                path = Path(d)/f'{index}.ics'
                path.write_bytes(data)
                paths.append(path)
            separate = command(*reversed(paths))
            self.assertEqual(separate.returncode, 0, separate.stderr)
            self.assertEqual(without_provenance(ledger), without_provenance(json.loads(separate.stdout)))

    def test_last_component_error_preserves_prior_publication(self):
        data = REQUEST.read_bytes()
        with tempfile.TemporaryDirectory() as d:
            broken, out = Path(d)/'broken.ics', Path(d)/'report.json'
            for old, new in [(b'20261223T123000Z', b'20261323T123000Z'),
                             (b'UID:critique@studio.example\r\n', b'UID:different@studio.example\r\n')]:
                with self.subTest(new=new):
                    before, after = data.rsplit(old, 1)
                    broken.write_bytes(before + new + after)
                    out.write_text('keep prior publication')
                    call = command('--output', out, INBOX/'01-closure.ics', broken)
                    self.assertEqual(call.returncode, 2)
                    self.assertEqual(call.stdout, '')
                    self.assertIn('VEVENT[3]', call.stderr)
                    self.assertEqual(out.read_text(), 'keep prior publication')

    def test_valid_cross_attachment_conflict_publishes_with_component_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            opposing, out = Path(d)/'other.ics', Path(d)/'report.json'
            opposing.write_bytes(split_envelope(REQUEST.read_bytes())[-1].replace(
                b'Lunchtime critique', b'Evening critique'))
            call = command('--output', out, REQUEST, opposing)
            self.assertEqual(call.returncode, 3, call.stderr)
            report = json.loads(out.read_text())
            self.assertEqual(report['head_conflicts'], 1)
            candidates = report['events'][2]['history'][0]['variants']
            observed = {(s['file'], s['vevent']) for v in candidates for s in v['components']}
            self.assertEqual(observed, {(str(REQUEST), 3), (str(opposing), 1)})
