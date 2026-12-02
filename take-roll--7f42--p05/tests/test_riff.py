import io
import unittest
from examples.make_day import chunk, fmt, riff

class Walk(unittest.TestCase):
    def test_skip_padded_unknown_and_find_metadata_after_audio(self):
        from take_roll import chunks
        wav = riff(chunk(b'JUNK', b'abc'), fmt(), chunk(b'data', bytes(40)), chunk(b'iXML', b'<BWFXML/>'))
        found = list(chunks(io.BytesIO(wav), len(wav)))
        self.assertEqual(found, [(b'JUNK', 20, 3), (b'fmt ', 32, 16), (b'data', 56, 40), (b'iXML', 104, 9)])
