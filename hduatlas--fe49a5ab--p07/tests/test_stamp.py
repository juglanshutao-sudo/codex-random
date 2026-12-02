import io
from ctypes.util import find_library
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import hduatlas as atlas
from fixture import calibration, image
from oracle import SAMPLE, cfitsio_aperture, reference_pixels, reference_wcs
from test_hduatlas import cli


class StampTests(unittest.TestCase):
    @unittest.skipUnless(find_library("cfitsio"), "optional libcfitsio oracle unavailable")
    def test_kepler_stamp_reopens_with_parent_coordinates(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "stamp.fits"
            cli("cutout", SAMPLE, "APERTURE", 4, 3, 7, 5, "--fits", dest)
            axes, values = reference_pixels(dest)
            source = cfitsio_aperture()
            self.assertEqual(axes, [4, 3])
            self.assertEqual(values, [source[(y-1)*10+x-1] for y in range(3,6) for x in range(4,8)])
            coords = reference_wcs(dest)
            for axis, n, start in ((1, 4, 4), (2, 3, 3)):
                for local in range(1, n+1):
                    world = coords[f"CRVAL{axis}"] + (local-coords[f"CRPIX{axis}"])*coords[f"CDELT{axis}"]
                    self.assertEqual(world, local-1+start)
            raw = dest.read_bytes()
            self.assertIn(b"KIC 8644288", raw[:2880])
            self.assertIn(SAMPLE.name.encode(), raw[:2880])
            self.assertNotIn(b"RA---TAN", raw[:2880])
            self.assertNotIn(b"CHECKSUM", raw[:2880])
            self.assertEqual(len(raw), 5760)

    def test_undefined_and_floating_payload_bits_preserved(self):
        # A noncanonical quiet NaN payload, negative zero, and two finite values.
        source = image(-32, 2, 2, data=bytes.fromhex("7fc12345800000003f800000c0000000"))
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "stamp.fits"
            file = io.BytesIO(source)
            atlas.write_stamp(file, atlas.walk(file)[0], (1,1,2,2), dest)
            self.assertEqual(dest.read_bytes()[2880:2896], source[2880:2896])
            dest.unlink()
            file = io.BytesIO(calibration())
            atlas.write_stamp(file, atlas.walk(file)[0], (1,2,2,2), dest)
            file = io.BytesIO(dest.read_bytes())
            obj = atlas.walk(file)[0]
            rows = list(atlas.pixel_rows(file, obj, 1,1,2,1))
            self.assertEqual([(r[4],r[5],r[6]) for r in rows],
                             [("","blank","adu/s"), (74.25,"ok","adu/s")])
            if find_library("cfitsio"):
                self.assertEqual(reference_pixels(dest), ([2,1], [None,74.25]))

    def test_existing_output_and_failed_write(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dest = root / "existing.fits"
            dest.write_bytes(b"keep me")
            result = cli("cutout", SAMPLE, 2, 1,1,1,1, "--fits", dest, check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(dest.read_bytes(), b"keep me")
            file = io.BytesIO(calibration())
            obj = atlas.walk(file)[0]
            with patch.object(atlas, "window_chunks", side_effect=OSError("read failed")):
                with self.assertRaises(OSError):
                    atlas.write_stamp(file, obj, (1,1,2,1), root/"new.fits")
            self.assertEqual(list(root.iterdir()), [dest])
