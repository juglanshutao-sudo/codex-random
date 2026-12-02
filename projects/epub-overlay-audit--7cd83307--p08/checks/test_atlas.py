"""End-to-end tests exercise the public entrypoint and read its export."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'examples'))
import build


class Audit(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.book = self.folder/'book.epub'
        self.out = self.folder/'atlas.json'

    def invoke(self, files=None, expected=0, extra=()):
        if files is not None:
            build.write(self.book, files)
        proc = subprocess.run([sys.executable, '-B', str(ROOT/'atlas.py'), str(self.book), '-o', str(self.out), *extra],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        return json.loads(self.out.read_text()) if expected != 2 else proc.stderr

    def test_complete(self):
        report = self.invoke(build.members())
        self.assertEqual(report['diagnostics'], [])
        a, b = report['chapters']
        self.assertEqual([p['phrase'] for p in a['passages']], ['River watch.', 'The river rose at dawn.'])
        self.assertEqual(a['coverage'], {'eligible':4, 'targeted':4, 'recorded':4})
        self.assertEqual(b['passages'][0]['asset'], a['passages'][0]['asset'])
        self.assertEqual(float(report['duration_s']), 9)

    def test_broken(self):
        r = self.invoke(build.members(True), 1)
        ds = {d['code']:d for d in r['diagnostics']}
        self.assertEqual(set(ds), {'reading-order','repeated-text','audio-overlap-or-rewind','invalid-audio',
                                   'unresolved-target','unmapped-text'})
        self.assertEqual(ds['repeated-text']['earlier_pars'], [1])
        self.assertEqual(ds['unmapped-text']['runs'], [4])
        self.assertIsNone(r['duration_s'])

    def test_hidden_tails_whitespace_img(self):
        f = build.members()
        f['EPUB/text/river watch.xhtml'] = build.doc('<div id="title"><b>A</b> <b>B</b><i hidden="">hide</i> C<img alt=" D"/><script>fn()</script> E</div><p id="river">F</p>')
        a = self.invoke(f)['chapters'][0]
        self.assertEqual(a['passages'][0]['phrase'], 'A B C D E')
        self.assertEqual(a['coverage']['eligible'], 6)

    def test_manifest_audio_and_block_transcript(self):
        for label, media in [('unlisted', None), ('non-audio', 'application/xhtml+xml'), ('vorbis', 'audio/ogg; codecs=vorbis')]:
            with self.subTest(label=label):
                f = build.members()
                if media is None:
                    f['EPUB/book.opf'] = f['EPUB/book.opf'].replace('href="sound/river.mp3"', 'href="sound/else.mp3"')
                else:
                    f['EPUB/book.opf'] = f['EPUB/book.opf'].replace('audio/mpeg', media)
                r = self.invoke(f, 1)
                self.assertEqual(r['counts'], {'error': 3})
                self.assertEqual(sum(c['coverage']['recorded'] for c in r['chapters']), 0)
                self.assertEqual(r['known_clip_sum_s'], '0')
                self.assertIsNone(r['duration_s'])
        f = build.members()
        f['EPUB/text/bridge.xhtml'] = build.doc('<section id="bridge"><p>Ri<b>v</b>er</p><div>Closing</div></section>')
        self.assertEqual(self.invoke(f)['chapters'][1]['passages'][0]['phrase'], 'River Closing')

    def test_tts_unknown_and_document_target(self):
        f = build.members()
        f['EPUB/timing/one.smil'] = build.overlay('river%20watch.xhtml', [build.cue('river%20watch.xhtml', audio=False)])
        a = self.invoke(f)['chapters'][0]
        self.assertEqual(a['coverage'], {'eligible':4, 'targeted':4, 'recorded':0})
        self.assertEqual(a['passages'][0]['playback'], 'tts')
        self.assertIsNone(a['duration_s'])

    def test_ambiguous_id_missing_asset(self):
        f = build.members()
        f['EPUB/text/bridge.xhtml'] = build.doc('<p id="bridge">One.</p><p id="bridge">Two.</p>')
        del f['EPUB/sound/river.mp3']
        r = self.invoke(f, 1)
        self.assertEqual(r['chapters'][1]['coverage']['targeted'], 0)
        self.assertEqual(r['chapters'][0]['coverage']['recorded'], 0)
        self.assertIn('duplicate-id', [d['code'] for d in r['diagnostics']])

    def test_missing_end_bad_clock_or_root(self):
        for end in [None, '00:92', '1e5', '-2s']:
            with self.subTest(end=end):
                f = build.members()
                f['EPUB/timing/two.smil'] = build.overlay('bridge.xhtml', [build.cue('bridge.xhtml#bridge','6s',end)])
                r = self.invoke(f, 1 if end else 0)
                self.assertIsNone(r['duration_s'])
        self.book.write_bytes(b'plain text')
        self.out.write_text('previous')
        self.assertIn('Cannot audit', self.invoke(expected=2))
        self.assertEqual(self.out.read_text(), 'previous')

    def test_duration_and_unknown_reference(self):
        f = build.members()
        f['EPUB/book.opf'] = f['EPUB/book.opf'].replace('>9s<','>15s<')
        r = self.invoke(f, 1)
        self.assertEqual(r['diagnostics'][0]['code'], 'duration-mismatch')
        f['EPUB/timing/two.smil'] = build.overlay('bridge.xhtml', [build.cue('../../../outside#bridge')])
        r = self.invoke(f, 1)
        self.assertTrue(any('above EPUB root' in d['detail'] for d in r['diagnostics']))

    @unittest.skipUnless(shutil.which('ffprobe'), 'optional FFprobe')
    def test_media_measurement(self):
        f = build.members()
        f['EPUB/timing/two.smil'] = build.overlay('bridge.xhtml', [build.cue('bridge.xhtml#bridge', '6s', None)])
        r = self.invoke(f, extra=['--probe-audio'])
        measured = r['audio_measurements']['EPUB/sound/river.mp3']
        self.assertEqual((measured['decoded_samples'], measured['duration_s']), (144000, '9'))
        self.assertEqual(r['chapters'][1]['passages'][0]['end_source'], 'measured')
        self.assertEqual(float(r['duration_s']), 9)
        f['EPUB/sound/river.mp3'] = b'An XHTML snippet with an incorrect MP3 declaration.'
        r = self.invoke(f, 1, extra=['--probe-audio'])
        self.assertEqual(r['counts'], {'error': 3})
        self.assertEqual(sum(c['coverage']['recorded'] for c in r['chapters']), 0)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'optional codec comparison')
    def test_core_audio_encodings(self):
        for name, codec, declaration, expected_codec in [('speech.m4a', 'aac', 'audio/mp4', 'aac'),
                                                        ('speech.ogg', 'libopus', 'audio/ogg; codecs=opus', 'opus')]:
            with self.subTest(fmt=declaration):
                asset = self.folder/name
                subprocess.run(['ffmpeg', '-v', 'error', '-i', str(ROOT/'examples/river.mp3'),
                                '-c:a', codec, str(asset)], check=True)
                f = build.members()
                del f['EPUB/sound/river.mp3']
                f['EPUB/sound/'+name] = asset.read_bytes()
                for path in ['EPUB/book.opf', 'EPUB/timing/one.smil', 'EPUB/timing/two.smil']:
                    f[path] = f[path].replace('river.mp3', name).replace('audio/mpeg', declaration)
                r = self.invoke(f, extra=['--probe-audio'])
                measure = r['audio_measurements']['EPUB/sound/'+name]
                self.assertEqual(measure['codec'], expected_codec)
                self.assertAlmostEqual(float(measure['duration_s']), 9, places=3)

    def test_deterministic_example_export(self):
        f = build.members()
        self.invoke(f)
        self.assertEqual(self.book.read_bytes(), (ROOT/'examples/river.epub').read_bytes())
        self.assertEqual(self.out.read_bytes(), (ROOT/'evidence/river.json').read_bytes())
        with ZipFile(self.book) as z:
            self.assertEqual(z.namelist()[0], 'mimetype')
            self.assertGreater(len(z.read('EPUB/sound/river.mp3')), 30000)


if __name__ == '__main__':
    unittest.main(verbosity=2)
