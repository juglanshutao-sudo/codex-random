import unittest
from framejetty import encode_chunks, receive


class WireTests(unittest.TestCase):
    def test_exact_boundary(self):
        block = b'x' * 254
        wire = b'\xff' + block
        self.assertEqual(b''.join(encode_chunks([block])), wire + b'\0')
        for tail, payload in [(b'',block),(b'\1',block),(b'\1\1',block + b'\0')]:
            self.assertEqual(next(receive([wire,tail,b'\0'])).payload, payload)

    def test_golden(self):
        for raw, body in [(b'',b'\1'),(b'\0',b'\1\1'),(b'\0\0',b'\1\1\1'),
                          (b'a\0b',b'\2a\2b'),(b'a\0',b'\2a\1')]:
            self.assertEqual(b''.join(encode_chunks([raw])), body + b'\0')
            self.assertEqual(next(receive([body,b'\0'])).payload, raw)

    def test_offsets_every_partition(self):
        stream = b'\1\0\4x\0\2A\0'
        for mask in range(1 << (len(stream)-1)):
            cuts = [0] + [i for i in range(1,len(stream)) if mask & (1 << (i-1))] + [len(stream)]
            rows = list(receive([stream[a:b] for a,b in zip(cuts,cuts[1:])]))
            self.assertEqual([r.payload for r in rows],[b'',None,b'A'])
            self.assertEqual((rows[1].error,rows[1].offset,rows[1].start,rows[1].end),
                             ('short_block',2,2,5))

    def test_oversize_and_eof(self):
        rows = list(receive([b'\1'*9,b'\0\0\3AB\0\1'], max_body=3))
        self.assertEqual([(r.error,r.offset,r.payload) for r in rows],
                         [('over_limit',3,None),('empty_body',10,None),(None,None,b'AB'),
                          ('unterminated',16,None)])

    def test_archive_short_reads(self):
        import io
        from framejetty import read_records

        class ShortReads(io.BytesIO):
            def read(self, n):
                return super().read(min(1, n))

        archive = ShortReads(b'\0\0\0\3abc\0\0\0\0')
        self.assertEqual(list(read_records(archive, 3)), [b'abc', b''])
