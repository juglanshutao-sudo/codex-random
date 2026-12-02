import json
import subprocess
import sys
import unittest
from pathlib import Path
from marc import decode_at

SAMPLE = (Path(__file__).resolve().parents[1]/'examples/tournier.mrc').read_bytes()


class OffsetTests(unittest.TestCase):
    def test_exact_invalid_component_of_prefixed_record(self):
        _, layout = decode_at(SAMPLE, 0)
        field = next(f for f in layout['fields'] if f['tag'] == '245')
        for pos in (field['start'], field['start']+1, field['entry']+2):
            damaged = bytearray(SAMPLE)
            damaged[pos] = ord('!')
            res = subprocess.run([sys.executable, 'folio.py', 'inspect', '-'],
                                 input=SAMPLE+damaged+SAMPLE, capture_output=True)
            rows = [json.loads(line) for line in res.stdout.splitlines()]
            self.assertEqual(res.returncode, 1)
            self.assertEqual(rows[1]['offset'], pos+len(SAMPLE))
            self.assertEqual(rows[2]['status'], 'ok')

    def test_locate_unicode_continuation_and_directory(self):
        _, layout = decode_at(SAMPLE, 0)
        field = next(f for f in layout['fields'] if f['tag'] == '245')
        for pos,part in [(field['entry']+5,'field_length'),(field['start']+1,'indicator_2'),
                         (field['start']+4,'subfield_text'),(field['end']-1,'field_terminator')]:
            out = subprocess.run([sys.executable, 'folio.py', 'locate', '-', str(len(SAMPLE)+pos)],
                                 input=SAMPLE*2, capture_output=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            item = json.loads(out.stdout)
            self.assertEqual((item['part'],item['tag'],item['record_start']), (part,'245',len(SAMPLE)))
