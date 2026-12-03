"""Black-box regression of placement.py. No shared numeric implementation."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
D = ROOT/'fixtures/duplex'
O = ROOT/'fixtures/opulo'

class PlacementAudit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def check_run(self, cad, cpl, profile, expected, directory='report'):
        out = self.base/directory
        run = subprocess.run([sys.executable,str(ROOT/'placement.py'),str(cad),str(cpl),
                              str(profile),'--out',str(out)],capture_output=True,text=True)
        self.assertEqual(run.returncode,expected,(run.stdout,run.stderr))
        if expected==2:
            self.assertFalse(out.exists())
            return run.stderr
        ET.parse(out/'overlay.svg')
        with (out/'parts.csv').open(newline='') as f:
            rows = {r['ref']:r for r in csv.DictReader(f)}
        return json.loads((out/'report.json').read_text()), rows

    def test_duplex(self):
        result, rows = self.check_run(D/'cad.csv',D/'cpl.csv',D/'profile.json',1)
        self.assertEqual(result['frames']['top']['selected'],'proper')
        self.assertEqual(result['frames']['bottom']['selected'],'mirrored')
        self.assertAlmostEqual(result['frames']['bottom']['candidates'][0]['residuals_mm']['B3'],25.4)
        self.assertEqual([r for r in rows if rows[r]['status']=='rotation'],['D3'])
        self.assertAlmostEqual(float(rows['D3']['expected_ccw_deg']),135)
        self.assertAlmostEqual(float(rows['D3']['delta_deg']),90)
        self.assertAlmostEqual(float(rows['D2']['expected_x_mm']),67.30)
        self.assertAlmostEqual(float(rows['D2']['expected_y_mm']),18.35)
        self.assertAlmostEqual(float(rows['D2']['dx_mm']),0.5)
        for ref,status in [('C1','ok'),('U1','ok'),('D4','ok'),('J7','angle_unknown'),('R7','wrong_side'),
                           ('C9','missing_cpl'),('V1','missing_cad')]:
            self.assertEqual(rows[ref]['status'],status)
        self.assertEqual(float(rows['U1']['offset_deg']),30)

    def test_missing_factory_part_in_verified_and_ambiguous_frames(self):
        _,rows=self.check_run(D/'cad.csv',D/'cpl.csv',D/'profile.json',1)
        missing=rows['C9']
        self.assertAlmostEqual(float(missing['expected_x_mm']),27.14)
        self.assertAlmostEqual(float(missing['expected_y_mm']),42.86)
        for key in ('actual_x_mm','actual_y_mm','dx_mm','dy_mm','distance_mm','delta_deg'):
            self.assertEqual(missing[key],'')
        svg=ET.parse(self.base/'report/overlay.svg')
        self.assertTrue(any(n.text=='C9' for n in svg.iter() if n.tag.endswith('}text')))
        cad=self.base/'cad.csv'
        cpl=self.base/'cpl.csv'
        cad.write_text((D/'cad.csv').read_text().replace('F3,Fid,Fiducial,0.25,0.5','F3,Fid,Fiducial,0.25,0'))
        cpl.write_text((D/'cpl.csv').read_text().replace('F3,37.3,26.35','F3,50,26.35'))
        result,rows=self.check_run(cad,cpl,D/'profile.json',1,'ambiguous')
        self.assertEqual(result['frames']['top']['status'],'ambiguous')
        self.assertEqual(rows['C9']['expected_x_mm'],'')
        svg=ET.parse(self.base/'ambiguous/overlay.svg')
        self.assertFalse(any(n.text=='C9' for n in svg.iter() if n.tag.endswith('}text')))

    def test_source(self):
        result, rows = self.check_run(O/'ftp-top.pos',O/'cpl.csv',O/'profile.json',1)
        self.assertEqual(result['counts'],{'ok':81,'position':1,'rotation':1})
        self.assertEqual(rows['D2']['status'],'rotation')
        self.assertAlmostEqual(float(rows['D2']['delta_deg']),90)
        self.assertAlmostEqual(float(rows['R10']['dx_mm']),0.5)

    def test_collinear(self):
        cad=self.base/'cad.csv'; cpl=self.base/'cpl.csv'
        cad.write_text((D/'cad.csv').read_text().replace('B3,Fid,Fiducial,0.25,0.5','B3,Fid,Fiducial,0.25,0'))
        cpl.write_text((D/'cpl.csv').read_text().replace('B3,73.65,24.7','B3,73.65,12'))
        result,rows=self.check_run(cad,cpl,D/'profile.json',1)
        self.assertEqual(result['frames']['bottom']['status'],'ambiguous')
        self.assertEqual(rows['D2']['status'],'ambiguous_frame')
        self.assertEqual(rows['D2']['dx_mm'],'')

    def test_bad_holdout(self):
        cpl=self.base/'cpl.csv'
        cpl.write_text((D/'cpl.csv').read_text().replace('B3,73.65,24.7','B3,73.65,29.7'))
        result, rows=self.check_run(D/'cad.csv',cpl,D/'profile.json',1)
        self.assertEqual(result['frames']['bottom']['status'],'inconsistent')
        self.assertEqual(rows['D4']['status'],'inconsistent_frame')

    def test_clean_corrected_counterpart(self):
        cpl=self.base/'cpl.csv'
        with (O/'cpl.csv').open() as f, cpl.open('w',newline='') as g:
            writer=csv.writer(g)
            for row in csv.reader(f):
                if row[0]=='D2':
                    row[4]='45'
                if row[0]=='R10':
                    row[1]='80'
                writer.writerow(row)
        result,_=self.check_run(O/'ftp-top.pos',cpl,O/'profile.json',0)
        self.assertEqual(result['counts'],{'ok':83})

    def test_exported_direction_geometry_and_unknowns(self):
        _,rows=self.check_run(D/'cad.csv',D/'cpl.csv',D/'profile.json',1)
        svg=ET.parse(self.base/'report/overlay.svg')
        panels={g.get('data-ref'):g for g in svg.iter() if g.get('data-role')=='orientation-review'}
        self.assertEqual(set(panels),{'D3','J7','U1'})

        def bearings(panel):
            result={}
            for line in panel:
                role=line.get('data-role','')
                if role.endswith('-heading'):
                    dx=float(line.get('x2'))-float(line.get('x1'))
                    dy=float(line.get('y1'))-float(line.get('y2'))
                    result[role]=math.degrees(math.atan2(dy,dx)) % 360
            return result

        d3=bearings(panels['D3'])
        self.assertAlmostEqual(d3['expected-heading'],135)
        self.assertAlmostEqual(d3['actual-heading'],225)
        self.assertEqual(set(bearings(panels['J7'])),{'actual-heading'})
        self.assertEqual(rows['J7']['angle_missing'],'package zero evidence')
        self.assertAlmostEqual(float(rows['U1']['transformed_ccw_deg']),90)
        self.assertAlmostEqual(bearings(panels['U1'])['expected-heading'],120)
        self.assertAlmostEqual(bearings(panels['U1'])['actual-heading'],120)

        cfg=json.loads((D/'profile.json').read_text())
        cfg['angles']['bottom']['cpl']=None
        cfgpath=self.base/'no-cpl-angle.json';cfgpath.write_text(json.dumps(cfg))
        _,rows=self.check_run(D/'cad.csv',D/'cpl.csv',cfgpath,1,'unknown')
        self.assertEqual(rows['D3']['angle_missing'],'CPL angle convention')
        self.assertEqual(rows['D3']['delta_deg'],'')
        svg=ET.parse(self.base/'unknown/overlay.svg')
        d3panel=next(g for g in svg.iter() if g.get('data-ref')=='D3')
        self.assertEqual(set(bearings(d3panel)),{'expected-heading'})

    def test_wraparound_delta(self):
        cpl=self.base/'cpl.csv'
        cpl.write_text((D/'cpl.csv').read_text().replace('C1,30.95,30.16,Top,360','C1,30.95,30.16,Top,359'))
        _,rows=self.check_run(D/'cad.csv',cpl,D/'profile.json',1)
        self.assertEqual(rows['C1']['status'],'ok')
        self.assertAlmostEqual(float(rows['C1']['delta_deg']),-1)

    def test_unit_mismatch_and_duplicate(self):
        config=json.loads((O/'profile.json').read_text()); config['cad_unit']='in'
        profile=self.base/'profile.json'; profile.write_text(json.dumps(config))
        self.assertIn('mismatch',self.check_run(O/'ftp-top.pos',O/'cpl.csv',profile,2))
        cpl=self.base/'cpl.csv'; cpl.write_text((D/'cpl.csv').read_text()+'F1,0,0,Top,0\n')
        self.assertIn('duplicate',self.check_run(D/'cad.csv',cpl,D/'profile.json',2))

if __name__=='__main__':
    unittest.main(verbosity=2)
