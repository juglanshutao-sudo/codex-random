"""Check persisted phase assets independently with direct tensor interpolation."""
import csv
import json
import unittest
from pathlib import Path
import numpy as np
from PIL import Image


def from_pixels(tex,view,xs,ys):
    n=len(tex)
    uu=np.clip(n*(xs-view[0])/view[2]-.5,0,n-1)
    vv=np.clip(n*(1-(ys-view[1])/view[2])-.5,0,n-1)
    ix=uu.astype(int)
    iy=vv.astype(int)
    # Two 1-D interpolation passes; inputs are fixed pixel-centre coordinates.
    rows=tex[:,ix]*(1-(uu-ix))+tex[:,np.minimum(ix+1,n-1)]*(uu-ix)
    values=rows[iy,:]*(1-(vv-iy))[:,None]+rows[np.minimum(iy+1,n-1),:]*(vv-iy)[:,None]
    return (values/255-.5)*12


class PhaseEvidence(unittest.TestCase):
    def test_persisted_cases_against_dense_scan(self):
        report=json.loads(Path('evidence/phase-summary.json').read_text())
        for name,row in report['cases'].items():
            case=Path('demo/phases')/name
            with self.subTest(case=name),Image.open(case/'field.png') as image:
                tex=np.array(image)
                view=json.loads((case/'field.json').read_text())['viewport']
                center=from_pixels(tex,view,np.array([74.]),np.array([16.]))[0,0]
                self.assertAlmostEqual(row['center_decode'],center,places=11)
                hole=from_pixels(tex,view,np.linspace(71.5,76.5,501),np.linspace(13.5,18.5,501))
                self.assertAlmostEqual(hole.min(),row['window_min'],delta=.02)
                xs=np.linspace(45,59,1401)
                ys=np.linspace(90,98,801)
                tip=from_pixels(tex,view,xs,ys)
                top=max(ys[np.any(tip>=0,axis=1)])
                self.assertAlmostEqual(96-top,row['tip_retreat'],delta=.03)

    def test_phase_table_complete_and_consistent(self):
        with open('evidence/phase-sweep.csv') as f:
            rows=list(csv.DictReader(f))
        summary=json.loads(Path('evidence/phase-summary.json').read_text())
        self.assertEqual({(int(r['ix']),int(r['iy'])) for r in rows},{(x,y) for x in range(8) for y in range(8)})
        self.assertEqual(len(rows),64)
        self.assertEqual(sum(float(r['center_decode'])<0 for r in rows),summary['center_open_count'])
        self.assertEqual(sum(float(r['window_min'])>=0 for r in rows),summary['window_filled_count'])
        tip=[float(r['tip_retreat']) for r in rows]
        self.assertEqual(min(tip),summary['tip_best'])
        self.assertEqual(max(tip),summary['tip_worst'])
        self.assertGreater(summary['center_open_count'],0)
        self.assertGreater(summary['window_filled_count'],0)
