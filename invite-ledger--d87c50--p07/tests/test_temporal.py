import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
INBOX = ROOT / 'examples/inbox'
MASTER_START = b'DTSTART:20261209T100000Z'
ORIGINAL_RID = b'RECURRENCE-ID:20261216T100000Z'
FORMS = {
    'UTC': (MASTER_START, ORIGINAL_RID),
    'DATE': (b'DTSTART;VALUE=DATE:20261209', b'RECURRENCE-ID;VALUE=DATE:20261216'),
    'FLOATING': (b'DTSTART:20261209T100000', b'RECURRENCE-ID:20261216T100000'),
}


def command(*paths):
    return subprocess.run([sys.executable, '-B', str(ROOT/'invite.py'), '--format', 'json',
                           *map(str, paths)], text=True, capture_output=True)


class TemporalTests(unittest.TestCase):
    def test_known_master_requires_compatible_recurrence_type(self):
        original = (INBOX/'03-series.ics').read_bytes()
        cancel = (INBOX/'04-occurrence.ics').read_bytes()
        with tempfile.TemporaryDirectory() as d:
            master, event = Path(d)/'master.ics', Path(d)/'occurrence.ics'
            for expected, (dtstart, _) in FORMS.items():
                master.write_bytes(original.replace(MASTER_START, dtstart))
                for received, (_, rid) in FORMS.items():
                    with self.subTest(expected=expected, received=received):
                        event.write_bytes(cancel.replace(ORIGINAL_RID, rid))
                        call = command(master, event)
                        if expected == received:
                            self.assertEqual(call.returncode, 0, call.stderr)
                            self.assertEqual(json.loads(call.stdout)['events'][1]['decision'], 'cancelled')
                        else:
                            self.assertEqual(call.returncode, 2)
                            self.assertEqual(call.stdout, '')
                            for word in ('RECURRENCE-ID', 'DTSTART', expected, received, 'occurrence.ics'):
                                self.assertIn(word, call.stderr)

    def test_master_changes_temporal_type_after_old_exception(self):
        original = (INBOX/'03-series.ics').read_bytes()
        with tempfile.TemporaryDirectory() as d:
            master = Path(d)/'new-master.ics'
            master.write_bytes(original.replace(MASTER_START, FORMS['DATE'][0])
                               .replace(b'SEQUENCE:1', b'SEQUENCE:3'))
            call = command(master, INBOX/'04-occurrence.ics', INBOX/'03-series.ics')
            self.assertEqual(call.returncode, 0, call.stderr)
            event = json.loads(call.stdout)['events'][1]
            self.assertEqual((event['decision'], event['record_decision']), ('inherits-master', 'cancelled'))

    def test_cancel_before_any_request_then_add_older_request_to_inbox(self):
        # These are independent process runs on the growing durable inbox.
        with tempfile.TemporaryDirectory() as d:
            inbox = Path(d)
            (inbox/'cancel.ics').write_bytes((INBOX/'01-closure.ics').read_bytes())
            solo = command(*inbox.glob('*.ics'))
            self.assertEqual(solo.returncode, 0, solo.stderr)
            row, = json.loads(solo.stdout)['events']
            self.assertEqual((row['decision'], len(row['history'])), ('cancelled', 1))
            (inbox/'request.ics').write_bytes((INBOX/'02-late-invite.ics').read_bytes())
            joined = command(*inbox.glob('*.ics'))
            self.assertEqual(joined.returncode, 0, joined.stderr)
            row, = json.loads(joined.stdout)['events']
            self.assertEqual((row['decision'], [r['sequence'] for r in row['history']]), ('cancelled', [3, 2]))

    def test_detached_exception_can_precede_any_master(self):
        call = command(INBOX/'04-occurrence.ics')
        self.assertEqual(call.returncode, 0, call.stderr)
        row, = json.loads(call.stdout)['events']
        self.assertEqual(row['decision'], 'cancelled')
