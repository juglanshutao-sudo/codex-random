from pathlib import Path
import struct
import unittest

from pcxproof import PCX, PCXError

SAMPLES = Path(__file__).with_name('samples')


def fixture(width=9, height=1, bits=1, planes=2, stride=4, raster=b'\xc8\x81', encoding=1):
    head = bytearray(128)
    head[:4] = bytes((10, 5, encoding, bits))
    struct.pack_into('<4H', head, 4, 3, 7, width + 2, height + 6)
    for n in range(16):
        head[16 + 3*n:19 + 3*n] = bytes((n, 16 + n, 32 + n))
    head[65] = planes
    struct.pack_into('<H', head, 66, stride)
    return bytes(head) + raster


class DecoderTests(unittest.TestCase):
    def test_shared_run_and_origin(self):
        img = PCX(fixture())
        self.assertEqual(img.pixel(8, 0)['index'], 3)
        pixel = img.pixel(8, 0)
        self.assertEqual(pixel['file_xy'], [11, 7])
        self.assertEqual(pixel['rgb'], [3, 19, 35])
        self.assertEqual(pixel['palette_rgb_span'], [25, 28])
        self.assertEqual([p['row_byte'] for p in pixel['planes']], [1, 5])
        self.assertTrue(all(p['run']['file_span'] == [128, 130] for p in pixel['planes']))
        self.assertEqual(img.summary()['unused_low_bits_last_visible_byte'], 7)

    def test_literal_and_escaped_token(self):
        img = PCX(fixture(width=2, bits=8, planes=3, stride=2,
                          raster=bytes.fromhex('01c1c0c2ff0002')))
        self.assertEqual(img.pixel(1, 0)['rgb'], [192, 255, 2])
        self.assertEqual(img.pixel(0, 0)['planes'][1]['run']['encoded_hex'], 'c2ff')
        self.assertEqual(bytes(next(img.rgb_rows())), bytes.fromhex('01ff00c0ff02'))

    def test_raw_high_values_and_nonzero_padding(self):
        img = PCX(fixture(width=1, planes=3, bits=8, stride=2, encoding=0,
                          raster=bytes.fromhex('fffffefe7fef')))
        self.assertEqual(img.pixel(0, 0)['rgb'], [255, 254, 127])
        self.assertEqual(bytes(next(img.rgb_rows())), bytes.fromhex('fffe7f'))
        self.assertEqual(img.summary()['whole_padding_bytes_per_plane'], 1)

    def test_mono_has_no_stored_color_source(self):
        for header_palette in (b'\0' * 6, bytes.fromhex('112233aaccee')):
            encoded = bytearray(fixture(width=2, planes=1, stride=2, raster=b'\x40\0'))
            encoded[16:22] = header_palette
            img = PCX(bytes(encoded))
            self.assertEqual(img.pixel(1, 0)['palette_rgb_span'], None)
            self.assertEqual(img.pixel(1, 0)['index'], 1)
            self.assertEqual(img.pixel(1, 0)['rgb'], [255, 255, 255])
            self.assertEqual(bytes(next(img.rgb_rows())), bytes.fromhex('000000ffffff'))

    def test_damaged_files_have_offset(self):
        for raster, offset in [(b'\xc2', 129), (b'\xc0\xff', 128), (b'\xc9\x00', 128),
                               (b'\xc7\x00', 130), (b'\xc8\x00\x00', 130)]:
            with self.assertRaises(PCXError) as ctx:
                PCX(fixture(raster=raster))
            self.assertEqual(ctx.exception.offset, offset)
        with self.assertRaisesRegex(PCXError, 'truncated row 1'):
            PCX(fixture(height=2))
        with self.assertRaisesRegex(PCXError, 'shorter'):
            PCX(fixture(stride=1))
        with self.assertRaisesRegex(PCXError, 'trailing VGA palette'):
            PCX((SAMPLES / 'hopper-index.pcx').read_bytes()[:-1])

    def test_palette_cannot_complete_damaged_row(self):
        data = (SAMPLES / 'hopper-index.pcx').read_bytes()
        with self.assertRaises(PCXError) as ctx:
            PCX(data[:-770] + data[-769:])
        self.assertIn('row', str(ctx.exception))

    def test_upstream_odd_stride_and_pixel_bounds(self):
        img = PCX.open(SAMPLES / 'odd_stride.pcx')
        self.assertTrue(img.summary()['odd_stride'])
        self.assertEqual(img.pixel(0, 0)['rgb'], [255, 255, 255])
        for x, y in [(-1, 0), (img.width, 0), (0, img.height)]:
            with self.assertRaises(ValueError):
                img.pixel(x, y)

    def test_reverse_shared_run_visible_and_padding(self):
        img = PCX(fixture())
        for offset, role in ((128, 'run-count'), (129, 'run-value')):
            hit = img.locate(offset)
            self.assertEqual(hit['role'], role)
            self.assertEqual(hit['y'], 0)
            for p in range(2):
                visible, tail, pad = [s for s in hit['segments'] if s['plane'] == p]
                self.assertEqual(visible['x_span'], [0, 9])
                self.assertEqual(tail['lsb_mask'], 127)
                self.assertEqual(pad['plane_byte_span'], [2, 4])

    def test_reverse_original_files_and_palette_regions(self):
        for path in SAMPLES.glob('*.pcx'):
            img = PCX.open(path)
            for y in (0, img.height // 2, img.height - 1):
                for x in (0, img.width // 2, img.width - 1):
                    pixel = img.pixel(x, y)
                    for component in pixel['planes']:
                        for offset in range(*component['run']['file_span']):
                            reverse = img.locate(offset)
                            self.assertEqual(reverse['y'], y)
                            self.assertTrue(any(s['plane'] == component['plane']
                                                and s['kind'] == 'visible' and s['x_span'][0] <= x < s['x_span'][1]
                                                for s in reverse['segments']))
                    if pixel['palette_rgb_span']:
                        for i, offset in enumerate(range(*pixel['palette_rgb_span'])):
                            hit = img.locate(offset)
                            self.assertEqual((hit['palette_index'], hit['channel']), (pixel['index'], 'RGB'[i]))
            self.assertEqual(img.locate(0)['region'], 'header')
            if img.bits == 8 and img.planes == 1:
                self.assertEqual(img.locate(img.data_end)['region'], 'vga-palette-marker')
            with self.assertRaises(ValueError):
                img.locate(len(img.data))

    def test_palette_dump_matches_source(self):
        for path in SAMPLES.glob('*.pcx'):
            img = PCX.open(path)
            entries = img.palette()['entries']
            for entry in entries:
                span = entry['file_span']
                if span is not None:
                    self.assertEqual(bytes(entry['rgb']), img.data[slice(*span)])
            pixel = img.pixel(0, 0)
            if pixel['index'] is not None:
                self.assertEqual(entries[pixel['index']]['rgb'], pixel['rgb'])
            else:
                self.assertEqual(entries, [])

    def test_actual_samples_raster_consistency(self):
        for path in SAMPLES.glob('*.pcx'):
            img = PCX.open(path)
            for y, row in enumerate(img.rgb_rows()):
                if y not in (0, img.height // 2, img.height - 1):
                    continue
                for x in (0, img.width // 2, img.width - 1):
                    self.assertEqual(bytes(img.pixel(x, y)['rgb']), row[3*x:3*x+3])


if __name__ == '__main__':
    unittest.main()
