import unittest

from ribbon import decode, Paper


def band(mode, data):
    return b'\x1b*' + bytes((mode,)) + len(data).to_bytes(2, 'little') + data


class Geometry(unittest.TestCase):
    def test_pin_order_and_pitch(self):
        job = decode(band(0, b'\x81\x40') + band(1, b'\x80\x01'))
        self.assertEqual(job.marks[1], {(0,0):1, (0,210):1, (36,30):1, (72,0):1, (90,210):1})
        self.assertEqual(job.x, 108)

    def test_printer_controls_are_data_inside_graphics(self):
        self.assertEqual(decode(band(0, b'\r\n\x1b')).x, 108)

    def test_line_spacing_and_cr_overstrike(self):
        job = decode(band(0, b'\x80') + b'\r' + band(1, b'\x80') + b'\x1b3\x18\n' + band(0, b'\x01'))
        self.assertEqual(job.marks[1], {(0,0):2,(0,450):1})
        self.assertEqual((job.x,job.y), (36,240))

    def test_default_feed_and_reset(self):
        job = decode(b'\x1b3\x01\n\x1b@\n')
        self.assertEqual(job.y, 370)

    def test_form_feed_keeps_impressions(self):
        job = decode(band(0,b'\x80') + b'\x0c' + band(0,b'\x01'))
        self.assertEqual(job.marks[2], {(0,210):1})
        self.assertEqual(job.marks[1], {(0,0):1})

    def test_little_endian_column_count(self):
        job = decode(band(0, bytes(256) + b'\x80'))
        self.assertEqual(job.marks[1], {(9216,0):1})

    def test_truncated_command_has_exact_failing_offset(self):
        job = decode(band(0,b'\x01') + b'\x1b*\x00\x04\x00\xff')
        self.assertEqual(job.error['code'], 'truncated-payload')
        self.assertEqual(job.error['offset'], 12)
        self.assertEqual(job.x, 36)

    def test_index_inside_payload(self):
        job = decode(band(0, b'\x00\x81'))
        detail = job.inspect(6)
        self.assertEqual((detail['column'],detail['x'],detail['pins']), (1,36,[1,8]))

    def test_width_overrun_consumes_full_command(self):
        job = decode(band(0, b'\x80' * 61) + b'\r' + band(0,b'\x80'), Paper(1,1))
        self.assertEqual(len(job.marks[1]), 60)
        self.assertEqual(job.marks[1][0,0], 2)
        self.assertEqual(job.warnings[0]['offset'],65)
