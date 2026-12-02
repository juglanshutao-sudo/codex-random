import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ledger import InputError
import itip

ROOT = Path(__file__).resolve().parents[1]
INBOX = ROOT / 'examples/inbox'
CONFLICTS = ROOT / 'examples/contradictions'


class FilesTests(unittest.TestCase):
    @staticmethod
    def run_cli(*args):
        return subprocess.run([sys.executable, '-B', str(ROOT/'invite.py'), *map(str, args)],
                              text=True, capture_output=True)

    @staticmethod
    def sample():
        return (INBOX/'03-series.ics').read_bytes()

    def test_end_to_end(self):
        files = list(sorted(INBOX.glob('*.ics')))
        first = self.run_cli('--format', 'json', *files)
        self.assertEqual(first.returncode, 0, first.stderr)
        replay = self.run_cli('--format', 'json', *reversed(files), files[0], files[3])
        self.assertEqual(first.stdout, replay.stdout)
        entries = json.loads(first.stdout)['events']
        self.assertEqual([(e['uid'].split('@')[0], e['decision']) for e in entries],
                         [('critique', 'active'), ('critique', 'cancelled'), ('open-day', 'active'),
                          ('proof', 'active'), ('workshop', 'cancelled')])
        self.assertEqual(entries[3]['summary'], 'Press proof in room B')
        self.assertEqual(len(entries[3]['history'][0]['variants'][0]['sources']), 2)
        self.assertIn('Press proof in room B', self.run_cli(*files).stdout)

    def test_conflict_exit_and_candidates(self):
        call = self.run_cli('--format', 'json', *sorted(CONFLICTS.glob('*.ics')))
        self.assertEqual(call.returncode, 3, call.stderr)
        row, = json.loads(call.stdout)['events']
        self.assertEqual(row['decision'], 'conflict')
        north, south = row['history'][0]['variants']
        self.assertIn('LOCATION:North entrance', north['properties'])
        self.assertIn('LOCATION:South entrance', south['properties'])

    def test_atomic_error_and_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/'report.json'
            out.write_text('previous\n')
            broken = Path(d)/'broken.ics'
            broken.write_bytes(self.sample().replace(b'20261201T090000Z', b'20261301T090000Z'))
            call = self.run_cli('--output', out, INBOX/'03-series.ics', broken)
            self.assertEqual(call.returncode, 2)
            self.assertEqual(out.read_text(), 'previous\n')
            self.assertEqual(call.stdout, '')
            self.assertIn('broken.ics', call.stderr)

    def test_datatypes_and_folded_unicode(self):
        data = self.sample().replace(b'SUMMARY:Weekly critique',
                                     b'SUMMARY:Caf\xc3\r\n \xa9\\, proof\\ncheck')
        for prop, expected in [(b';VALUE=DATE:20261216', ('DATE', '20261216')),
                               (b':20261216T100000Z', ('UTC', '20261216T100000Z')),
                               (b':20261216T100000', ('FLOATING', '20261216T100000'))]:
            record = itip.parse(data.replace(b'RRULE:', b'RECURRENCE-ID' + prop + b'\r\nRRULE:'), 'inbox')
            self.assertEqual(record.recurrence, expected)
            self.assertEqual(record.summary, 'Café, proof\ncheck')

    def test_literal_backslash_N_survives_payload_encoding(self):
        record = itip.parse(self.sample().replace(b'Weekly critique', br'Room \\N'), 'inbox')
        self.assertEqual(record.summary, r'Room \N')
        self.assertIn(r'SUMMARY:Room \\N', record.payload)

    def test_reject_invalid_or_unsupported(self):
        sample = self.sample()
        replacements = [(b'VERSION:2.0', b'VERSION:1.0'), (b'REQUEST', b'REPLY'),
                        (b'SEQUENCE:1', b'SEQUENCE:1\r\nSEQUENCE:2'),
                        (b'SEQUENCE:1', b'SEQUENCE:-1'), (b'SEQUENCE:1', b'SEQUENCE:2147483648'),
                        (b'DTSTAMP:20261201T090000Z', b'DTSTAMP:20261201T090000'),
                        (b'RRULE:', b'RECURRENCE-ID;RANGE=THISANDFUTURE:20261216T100000Z\r\nRRULE:'),
                        (b'DTSTART:', b'DTSTART;TZID=Europe/Paris:'),
                        (b'END:VEVENT', b'BEGIN:VALARM\r\nEND:VALARM\r\nEND:VEVENT'),
                        (b'END:VCALENDAR', b'END:VEVENT'), (b'RRULE:', b'BROKEN\r\nRRULE:'),
                        (b'RRULE:', b'STATUS:CANCELLED\r\nRRULE:')]
        for old, invalid in replacements:
            with self.subTest(invalid=invalid), self.assertRaises(InputError):
                itip.parse(sample.replace(old, invalid), 'inbox')

    def test_organizer_collision_aborts(self):
        with tempfile.TemporaryDirectory() as d:
            other = Path(d)/'other.ics'
            other.write_bytes(self.sample().replace(b'host@studio', b'visitor@studio'))
            call = self.run_cli(INBOX/'03-series.ics', other)
            self.assertEqual(call.returncode, 2)
            self.assertIn('multiple organizers', call.stderr)


if __name__ == '__main__':
    unittest.main()
