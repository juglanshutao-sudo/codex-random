import unittest

from packed import Field, PackedError, decode_field, encode_field


class GoldenBytes(unittest.TestCase):
    def test_published_internal_representations(self):
        # IBM Enterprise COBOL 6.4 Programming Guide, table 6;
        # GnuCOBOL Programmer's Guide, USAGE clause, note 5.
        cases = [(4, 'preferred', '01234C', '1234'),
                 (4, 'preferred', '01234D', '-1234'),
                 (4, 'unsigned', '01234F', '1234'),
                 (3, 'preferred', '015D', '-15')]
        for precision, signs, hex_value, number in cases:
            with self.subTest(hex_value=hex_value):
                field = Field('x', 0, precision, 0, signs)
                raw = bytes.fromhex(hex_value)
                self.assertEqual(decode_field(field, raw), number)
                self.assertEqual(encode_field(field, number), raw)

    def test_host_alternates_and_signed_zero(self):
        field = Field('amount', 2, 5, 2, 'host')
        for sign in 'ACEFBD':
            number = '-0.00' if sign in 'BD' else '0.00'
            raw = bytes.fromhex('00000' + sign)
            with self.subTest(sign=sign):
                self.assertEqual(decode_field(field, raw), number)
                self.assertEqual(encode_field(field, number, sign), raw)
        self.assertEqual(encode_field(field, '-0.00'), bytes.fromhex('00000d'))
        self.assertEqual(encode_field(field, '123.4500', 'B'), bytes.fromhex('12345c'))
        self.assertEqual(encode_field(field, '-1.00', 'B'), bytes.fromhex('00100b'))

    def test_scale_precision_and_syntax(self):
        field = Field('fraction', 0, 4, 4, 'preferred')
        self.assertEqual(decode_field(field, bytes.fromhex('00001D')), '-0.0001')
        self.assertEqual(encode_field(field, '+00.9999'), bytes.fromhex('09999C'))
        for bad in ['1', '0.00001', '1e-4', 'nan', '１', '1,2', '1.2.3', '', ' 0']:
            with self.subTest(value=bad), self.assertRaises(PackedError):
                encode_field(field, bad)
        maximum = Field('maximum', 0, 31, 2, 'preferred')
        text = '12345678901234567890123456789.01'
        raw = bytes.fromhex('1234567890123456789012345678901C')
        self.assertEqual(encode_field(maximum, text), raw)
        self.assertEqual(decode_field(maximum, raw), text)

    def test_invalid_nibbles_and_unsigned_negative_zero(self):
        field = Field('x', 0, 4, 2, 'preferred')
        for raw, nibble in [('11234C', 0), ('0A234C', 1), ('0123FC', 4),
                            ('012347', 5), ('01234B', 5), ('01234F', 5)]:
            with self.subTest(raw=raw), self.assertRaises(PackedError) as caught:
                decode_field(field, bytes.fromhex(raw))
            self.assertEqual(caught.exception.nibble, nibble)
        with self.assertRaises(PackedError):
            encode_field(Field('quantity', 0, 1, 0, 'unsigned'), '-0')


if __name__ == '__main__':
    unittest.main()
