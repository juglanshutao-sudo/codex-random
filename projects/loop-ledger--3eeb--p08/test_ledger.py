import json
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from loop_ledger import apply_definition, definition, regions, render, verify
from riff import Chunk, WaveError, chunks, encode_sampler, geometry, sampler, serialize, unique

HERE = Path(__file__).resolve().parent


def fixture():
    fmt = struct.pack('<HHIIHH', 1, 2, 8000, 32000, 4, 16)
    frames = [(i, -i) for i in range(5)]
    smpl = encode_sampler((12, 34, 125000, 61, 3, 24, 7), [(19, 1, 1, 3, 0, 5)], b'abc')
    return [Chunk(b'fmt ', fmt), Chunk(b'wxyz', b'A', b'\xff'),
            Chunk(b'smpl', smpl, b'\x9f'), Chunk(b'data', b''.join(struct.pack('<hh', *f) for f in frames)),
            Chunk(b'wxyz', b'B', b'\xbb')]


class LedgerTests(unittest.TestCase):
    def test_verbatim_vendor_fields_and_noop(self):
        original = fixture()
        blob = serialize(original)
        self.assertEqual(serialize(apply_definition(chunks(blob), definition(original))), blob)
        doc = definition(original)
        doc['loops'][0].update(end_frame_inclusive=4, fraction=4294967295)
        doc['pitch_fraction'] = 1 << 31
        changed = chunks(serialize(apply_definition(original, doc)))
        self.assertEqual([p.encode() for p in original if p.kind != b'smpl'],
                         [p.encode() for p in changed if p.kind != b'smpl'])
        self.assertEqual(original[2].padding, changed[2].padding)
        self.assertEqual(sampler(changed)[0], (12, 34, 125000, 61, 1 << 31, 24, 7))
        self.assertEqual(sampler(changed)[2], b'abc')
        verify(original, changed, doc)
        with self.assertRaises(WaveError):
            render(changed, 0, 1)

    def test_render_frame_order(self):
        original = fixture()
        for mode, seq in [('forward', [1,2,3]), ('alternating', [1,2,3,2]),
                          ('backward', [3,2,1])]:
            doc = definition(original)
            doc['loops'][0]['mode'] = mode
            changed = apply_definition(original, doc)
            pcm = unique(chunks(render(changed, 0, 2)), b'data')
            self.assertEqual(list(struct.iter_unpack('<hh', pcm)), [(i,-i) for i in seq * 2])
        doc['loops'][0].update(mode='alternating', start_frame=4, end_frame_inclusive=4)
        changed = apply_definition(original, doc)
        self.assertEqual(unique(chunks(render(changed, 0, 2)), b'data'), struct.pack('<hhhh', 4,-4,4,-4))

    def test_rejects_mismatched_bytes_or_intent(self):
        src = fixture()
        for pos, chunk in [(1, Chunk(b'wxyz', b'A', b'\0')), (3, Chunk(b'data', bytes(20))),
                           (2, Chunk(b'smpl',src[2].data[:-1]+b'd',src[2].padding))]:
            bad = src[:]
            bad[pos] = chunk
            with self.assertRaises(WaveError):
                verify(src, bad)
        doc = definition(src)
        doc['loops'] = []
        with self.assertRaises(WaveError):
            verify(src, src, doc)
        for name, value in [('end_frame_inclusive',5), ('start_frame',4), ('fraction',True), ('mode','oops')]:
            broken = definition(src)
            broken['loops'][0][name] = value
            with self.assertRaises(WaveError):
                apply_definition(src, broken)
        doc['source']['rate'] = 8001
        with self.assertRaises(WaveError):
            apply_definition(src, doc)

    def test_readable_pcm_layout(self):
        original = fixture()
        fmt, data = original[0], original[3]
        extensions = [(fmt.data + b"\x00", False),
                      (fmt.data + b"\x02\x00\xff", False),
                      (fmt.data + b"\x00\x00\xff", False),
                      (fmt.data + b"\x00\x00", True),
                      (fmt.data + b"\x02\x00ab", True)]
        with self.assertRaisesRegex(WaveError, "precede"):
            definition([data, fmt])
        for payload, valid in extensions:
            with self.subTest(payload=payload):
                parts = [Chunk(b"fmt ", payload), data]
                if valid:
                    self.assertEqual(geometry(parts), (8000, 5))
                else:
                    with self.assertRaisesRegex(WaveError, "fmt"):
                        definition(parts)

    def test_extensible_pcm_and_interval_table(self):
        # Six channels, 20 valid bits in 24-bit containers. Use explicit bytes
        # so a bug in the reader cannot bless the channel/valid-bit fields.
        fmt = bytes.fromhex("feff060080bb0000002f0d0012001800160014003f000000"
                            "0100000000001000800000aa00389b71")
        source = [Chunk(b"fmt ",fmt), Chunk(b"data",bytes(range(54)))]
        doc = definition(source)
        self.assertEqual((doc["source"]["frames"], doc["source"]["valid_bits"], doc["source"]["channel_mask"]),
                         (3,20,63))
        doc["loops"] = [dict(id=7,mode="backward",start_frame=1,end_frame_inclusive=2,fraction=0,play_count=0)]
        parts = apply_definition(source,doc)
        self.assertEqual(regions(parts).splitlines()[1].split("\t")[3:],
                         ["1","2","3","2","0.000020833","0.000062500"])
        out = chunks(render(parts,0,2))
        self.assertEqual(unique(out,b"fmt "),fmt)
        self.assertEqual(unique(out,b"data"),(bytes(range(36,54))+bytes(range(18,36)))*2)
        for offset, value in [(18,25),(20,3),(24,3)]:
            broken=bytearray(fmt)
            broken[offset]=value
            with self.subTest(offset=offset), self.assertRaises(WaveError):
                definition([Chunk(b"fmt ",bytes(broken)),source[1]])

    def test_structure_failures(self):
        a = serialize(fixture())
        for blob in [b'RIFF', a[:-1], a[:4]+struct.pack('<I',4)+a[8:], a[:12]+b'?']:
            with self.assertRaises(WaveError):
                chunks(blob)
        original = fixture()
        with self.assertRaises(WaveError):
            geometry(original+[original[3]])
        with self.assertRaises(WaveError):
            sampler(original+[original[2]])

    def test_cli_real_sample_reopen_and_existing_files(self):
        cli = [sys.executable, '-B', str(HERE/'loop_ledger.py')]
        original = HERE/'examples/flute.wav'
        plan = HERE/'examples/sustain.json'
        with tempfile.TemporaryDirectory() as tmp:
            out, audition = Path(tmp)/'A.wav', Path(tmp)/'B.wav'
            subprocess.run(cli+['apply', original, plan, out], check=True, capture_output=True)
            reopened = subprocess.check_output(cli+['inspect', out])
            self.assertEqual(json.loads(reopened), json.loads(plan.read_text()))
            subprocess.run(cli+['verify', original, out, '--definition', plan], check=True, capture_output=True)
            subprocess.run(cli+['render', out, audition, '--cycles', '3'], check=True, capture_output=True)
            with wave.open(str(audition)) as file, wave.open(str(original)) as source:
                self.assertEqual((file.getnchannels(),file.getsampwidth(),file.getframerate()), (2,3,44100))
                source.setpos(22050)
                block = source.readframes(43103-22050)
                self.assertEqual(file.readframes(file.getnframes()), block*3)
            before = out.read_bytes()
            collision = subprocess.run(cli+['render',out,out], capture_output=True)
            self.assertEqual(collision.returncode,2)
            self.assertEqual(before, out.read_bytes())


if __name__ == '__main__':
    unittest.main()
