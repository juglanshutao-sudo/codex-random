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

class Forensics(unittest.TestCase):
    def test_cutoff_separates_carriage_from_commanded_position(self):
        job = decode(band(0,b'\x80'*64), Paper(1,1))
        self.assertEqual(job.inspect(66)['x'], 2160)
        self.assertEqual(job.inspect(66)['intended_x'], 2196)
        self.assertEqual(job.inspect(66)['role'], 'clipped-column')
        self.assertEqual(job.inspect(66)['hits'], [])

    def test_lookup_reconstructs_the_two_offsets_that_hit_one_point(self):
        data = band(0,b'\x40') + b'\r' + band(1,b'\x40')
        job = decode(data)
        self.assertEqual([(v['offset'],v['pin']) for v in job.strikes(1,0,30)], [(5,2),(12,2)])
        self.assertEqual(job.strikes(1,0,0), [])

    def test_sample_offsets_recover_every_impact(self):
        from collections import defaultdict
        from pathlib import Path
        job = decode((Path(__file__).parent/'examples/tide.prn').read_bytes(), Paper(4,3))
        forward = defaultdict(list)
        for event in job.events:
            if 'payload' in event:
                for offset in range(event['payload'],event['end']):
                    point = job.inspect(offset)
                    for x, y in point['hits']:
                        forward[point['page'],x,y].append(offset)
        for (page,x,y), offsets in forward.items():
            self.assertEqual([hit['offset'] for hit in job.strikes(page,x,y)],offsets)
            self.assertEqual(job.marks[page][x,y], len(offsets))
        self.assertEqual(len(forward),len(job.marks[1]))

    def test_fractional_last_step_before_margin_and_bottom_pins(self):
        job = decode(band(1, bytes(119)) + band(4,b'\xff\xff'), Paper(1,1))
        self.assertEqual(job.x,2160)
        self.assertEqual(len(job.strikes(1,2142,210)),1)
        self.assertFalse(job.inspect(len(job.data)-1)['hits'])
        job = decode(b'\x1b3\xd7\n'+band(0,b'\xff'), Paper(1,1))
        self.assertEqual(job.marks[1],{(0,2150):1})
        self.assertEqual(job.warnings[0]['clipped_hits'],7)

    def test_unknown_command_stops_without_resync(self):
        job = decode(b'\x1b?\r'+band(1,b'\xff'))
        self.assertEqual(job.error['code'],'unknown-escape')
        self.assertEqual(job.inspect(2)['role'],'unparsed-after-error')
        self.assertFalse(job.marks)

    def test_all_six_densities_are_physically_consistent(self):
        for m, spacing in [(0,36),(1,18),(4,27),(5,30),(6,24),(7,15)]:
            with self.subTest(mode=m):
                job = decode(band(m,b'\x01\x80'))
                self.assertEqual(job.marks[1],{(0,210):1,(spacing,0):1})
                self.assertEqual(job.x,2*spacing)

    def test_all_truncations_and_unsupported_parameters(self):
        data = band(0,b'\xff\x01')
        for length in range(1,len(data)):
            with self.subTest(length=length):
                job=decode(data[:length])
                self.assertEqual(job.error['offset'],length)
                self.assertEqual(job.marks,{})
        self.assertEqual(decode(b'\x1b*\x00\x00\x20').error['code'],'invalid-column-count')
        self.assertEqual(decode(b'\x1b*\x02\x00\x00').error['code'],'unsupported-mode')

    def test_empty_forms_and_page_length(self):
        self.assertEqual(decode(b'\x0c\x0c').page_count,2)
        job=decode(b'\n'*6+band(0,b'\x80'),Paper(1,1))
        self.assertEqual(job.marks[2],{(0,0):1})
