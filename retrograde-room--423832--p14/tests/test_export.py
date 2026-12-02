import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
SMALL = """title Bell gate
tempo 120
meter 4/4
motif R:1/2 C4:1/2 C4:1
voice Left pan=5
voice Right order=reverse delay=1/2 instrument=glass
"""

def cli(*args):
    return subprocess.run([sys.executable, str(ROOT / "room.py"), *map(str, args)],
                          capture_output=True, text=True)

class ExportTests(unittest.TestCase):
    def test_reopen_and_rebuild_matches_audio_midi_and_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source, output = folder / 'new.canon', folder / 'out'
            source.write_text(SMALL)
            result = cli("build", source, "-o", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(cli("inspect", output / "score.canon").returncode, 0)
            rebuilt = folder / 'reopened'
            self.assertEqual(cli("build", output / "score.canon", "-o", rebuilt).returncode, 0)
            for filename in ['mix.wav', 'voices.mid', 'timeline.tsv', 'score.canon']:
                self.assertEqual((output / filename).read_bytes(), (rebuilt / filename).read_bytes())
            with wave.open(str(output / "mix.wav")) as stream:
                self.assertEqual(stream.getnchannels(), 2)
                silence = stream.readframes(stream.getframerate() // 4)
                self.assertFalse(any(silence))
                self.assertTrue(any(stream.readframes(stream.getframerate())))
            with (output / "timeline.tsv").open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual([r['start_q'] for r in rows], ['0','1/2','1','3/2','2'])
            self.assertEqual(rows[0]['Left'], 'R@1')
            self.assertEqual(rows[0]['Right'], '.')
            self.assertEqual(rows[2]['Left'], 'C4@3')
            self.assertEqual(rows[2]['Right'], '~C4@3')
            self.assertNotEqual(cli("build", source, "-o", output).returncode, 0)

    def test_error_leaves_no_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp) / 'bad.canon', Path(tmp) / 'bad'
            source.write_text(SMALL.replace('1/2','1/0'))
            result = cli("build", source, "-o", output)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())
            self.assertIn("line 4", result.stderr)

    def test_highest_midi_pitch_is_audible(self):
        from room_audio import RATE, oscillator
        table, step = oscillator('felt', 127)
        self.assertGreater(max(table), .1)
        self.assertLess(step/len(table)*RATE, RATE/2)

    def test_subsample_note_reports_source_and_preserves_symbolic_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / 'ghost.canon'
            for denominator in (16000, 4000, 2000):
                source.write_text(f"title Ghost\ntempo 480\nmeter 4/4\nmotif A4:1/{denominator}\nvoice Ghost\n")
                output = folder / 'out'
                result = cli('build', source, '-o', output)
                self.assertEqual(result.returncode, 2)
                self.assertIn('Ghost source 1', result.stderr)
                self.assertIn('--no-audio', result.stderr)
                self.assertFalse(output.exists())
                symbols = folder / str(denominator)
                result = cli('build', source, '-o', symbols, '--no-audio')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((symbols / 'voices.mid').is_file())
                self.assertTrue((symbols / 'timeline.tsv').is_file())
                self.assertFalse((symbols / 'mix.wav').exists())
