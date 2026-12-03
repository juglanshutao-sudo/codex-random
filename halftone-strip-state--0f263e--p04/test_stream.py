import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from edge_reference import compare_edges
from raster import pack_state, scan
from streaming import render


class StreamTests(unittest.TestCase):
    def test_all_block_parities_pbm_padding_and_checkpoint_portability(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); pgm=root/'source.pgm'; out=root/'out.pbm'; ck=root/'state.json'
            rng=np.random.default_rng(72)
            for width in [1,8,13]:
                src=rng.integers(0,256,(33,width),dtype='uint8'); src[0,0]=10
                pgm.write_bytes(f'P5\r\n# input owns first 0x0a pixel\r\n{width}# width\r\n33\r\n255# maxval\r\n'.encode()+src.tobytes())
                ref,row=scan(src,0,11)
                for size in [1,2,7,64]:
                    render(pgm,out,until=11,state_out=ck,block_rows=size)
                    with Image.open(out) as pic: np.testing.assert_array_equal(np.array(pic),ref)
                    import json
                    self.assertEqual(json.loads(ck.read_text()),pack_state(src,11,row))
                    render(pgm,out,resume=ck,block_rows=size)
                    with Image.open(out) as pic: np.testing.assert_array_equal(np.array(pic),scan(src,11,33,row)[0])

    def test_malformed_input_and_changed_source_preserve_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); pgm=root/'gray'; out=root/'old'; ck=root/'checkpoint';out.write_bytes(b'unchanged')
            for data in [b'P5\n1 1\n255\n', b'P5\n1 1\n255\nxx', b'P5\n1 1\n63\nx', b'P6\n1 1\n255\nx']:
                pgm.write_bytes(data)
                with self.assertRaises(ValueError):render(pgm,out)
                self.assertEqual(out.read_bytes(),b'unchanged')
            data=b'P5\n3 3\n255\n #\n012345'; pgm.write_bytes(data);render(pgm,out,until=1,state_out=ck)
            original=out.read_bytes();pgm.write_bytes(data[:-1]+b'0')
            with self.assertRaisesRegex(ValueError,'another input'):render(pgm,out,resume=ck)
            self.assertEqual(out.read_bytes(),original)

    def test_edge_references_reconstruct_and_match_preregistered_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(__file__).parent/'evidence/study';rows=compare_edges(base/'rasters.npz',Path(tmp)/'edge.csv')
            with (base/'measurements.csv').open() as f:
                ref={(int(r['strip']),int(r['phase']),r['mode']):float(r['seam_rmse']) for r in csv.DictReader(f) if r['target']=='edge'}
            self.assertEqual(len(rows),48)
            for r in rows:
                self.assertGreater(r['pixels'],0)
                self.assertAlmostEqual(r['sharp_target_rmse']**2,r['filtered_target_rmse']**2+r['source_blur_rmse']**2+2*r['cross_mean'],14)
                if r['region']=='all': self.assertAlmostEqual(r['filtered_target_rmse'],ref[r['strip'],r['phase'],r['mode']],14)

