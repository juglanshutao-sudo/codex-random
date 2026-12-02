import csv
from pathlib import Path
import tempfile
import unittest
import wave

from room_score import compile_score
from test_export import cli

DUET = """title Mirrored steps
tempo 120
meter 4/4
motif C4:1 D4:1 R:1 E4:1
voice Ground
voice Mirror invert=C4 transpose=12 instrument=glass
"""

class StudyTests(unittest.TestCase):
    def test_inversion_precedes_transposition_and_rest_is_preserved(self):
        line = compile_score(DUET).parts[1].events
        self.assertEqual([n.pitch for n in line], [72, 70, None, 68])

    def test_pair_motion_resets_at_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp); source = folder / 'duet.canon'; output = folder / 'duet'
            source.write_text(DUET)
            result = cli('build', source, '-o', output, '--no-audio')
            self.assertEqual(result.returncode, 0, result.stderr)
            with (output/'timeline.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual([r['motion'] for r in rows], ['', 'Ground/Mirror=contrary', '', ''])

    def test_audition_cuts_held_note_on_the_ensemble_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp); source = folder / 'duet.canon'
            source.write_text(DUET)
            full, cut = folder/'full.wav', folder/'cut.wav'
            base = ('audition', source, '--voice', 'Mirror')
            r = cli(*base, '-o', full)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = cli(*base, '--from-q', '1/2', '--to-q', '5/2', '-o', cut)
            self.assertEqual(r.returncode, 0, r.stderr)
            with wave.open(str(full)) as a, wave.open(str(cut)) as b:
                a.setpos(8000)
                self.assertEqual(b.getnframes(), 32000)
                self.assertEqual(a.readframes(32000), b.readframes(32000))
            self.assertNotEqual(cli(*base, '-o', full).returncode, 0)
            for flags in (['--voice', 'Missing'], ['--from-q', '3', '--to-q','2']):
                failed = folder/'bad.wav'
                result = cli('audition', source, '-o', failed, *flags)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(failed.exists())

    def test_perfect_parallel_fifth_is_identified(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp); source = folder/'p.canon'
            source.write_text(DUET.replace('invert=C4 transpose=12', 'transpose=7'))
            result = cli('build', source, '-o', folder/'out', '--no-audio')
            self.assertEqual(result.returncode, 0, result.stderr)
            with (folder/'out'/'timeline.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(rows[1]['motion'], 'Ground/Mirror=parallel(P5)')
