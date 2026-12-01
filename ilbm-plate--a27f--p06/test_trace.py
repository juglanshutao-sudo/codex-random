import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from examples.make_samples import calibration, make

HERE = Path(__file__).resolve().parent


class TraceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def export(self, data, name):
        src, dest = self.path/(name+".ilbm"), self.path/name
        src.write_bytes(data)
        subprocess.run([sys.executable,HERE/"plate.py",src,dest], check=True, capture_output=True)
        return src,dest

    def lookup(self, src, dest, x, y, error=None):
        result = subprocess.run([sys.executable,HERE/"trace.py",src,dest,str(x),str(y)],
                                capture_output=True,text=True)
        if error:
            self.assertEqual(result.returncode,2)
            self.assertIn(error,result.stderr)
            self.assertNotIn("Traceback",result.stderr)
            return
        self.assertEqual(result.returncode,0,result.stderr)
        return json.loads(result.stdout)

    def test_palette_twins_and_source_address(self):
        homes = []
        for name,first,expected in (("indices-01",0x40,0),("indices-10",0x80,1)):
            fixture = (HERE/"examples"/"trace-pair"/(name+".ilbm")).read_bytes()
            self.assertEqual(fixture,make(bytes((first,0)),width=2,height=1,depth=1,
                                         mask=0,palette=bytes.fromhex("123456123456")))
            s,d = self.export(fixture,name)
            homes.append(d)
            for x,index in ((0,expected),(1,1-expected)):
                row = self.lookup(s,d,x,0)
                self.assertEqual((row["index"],row["rgb"],row["opaque"]),(index,[18,52,86],True))
                self.assertEqual(row["opacity_source"],"no mask")
                proof = row["planes"][0]
                self.assertEqual(proof["kind"],"raw")
                self.assertEqual((proof["source_byte_offset"],proof["bit_number"],proof["bit"]),
                                 (88,7-x,index))
                self.assertEqual(row["palette_byte_offset"],48+3*index)
        for name in ("color.ppm","opaque.pbm"):
            self.assertEqual((homes[0]/name).read_bytes(),(homes[1]/name).read_bytes())

    def test_index_and_mask_semantics(self):
        for mode in (0,1,2):
            s,d=self.export(calibration(mode,1),str(mode))
            for x,y,index,mask in ((1,0,1,True),(2,0,2,True),(16,1,2,False)):
                row=self.lookup(s,d,x,y)
                self.assertEqual(row["index"],index)
                self.assertEqual(row["opaque"],(True,mask,index!=2)[mode])
                labels=("no mask","mask plane","transparent index")
                self.assertEqual(row["opacity_source"],labels[mode])
                self.assertEqual(len(row["planes"]),3 if mode==1 else 2)
                for p in row["planes"]:
                    self.assertEqual(p["kind"],"literal")
                    start,end=p["plane_row_span"]
                    self.assertEqual(p["packet_span"],[start+1,end])
                    self.assertEqual(p["source_byte_offset"],start+2+x//8)

    def test_maximum_packet_source_offsets(self):
        # BODY starts at offset 88. No-op, 128 literals, 128-byte repeat.
        data=make(b"\x80\x7f"+b"\xaa\x55"*64+b"\x81\xf0",width=1024,height=1,
                  depth=1,mask=1,compression=1,palette=bytes.fromhex("000000ffffff"))
        s,d=self.export(data,"maximum")
        row=self.lookup(s,d,1023,0)
        self.assertEqual((row["index"],row["opaque"]),(1,False))
        a,b=row["planes"]
        self.assertEqual((a["packet_span"],a["source_byte_offset"]),([89,218],217))
        self.assertEqual((b["packet_span"],b["source_byte_offset"],b["kind"]),([218,220],219,"repeat"))

    def test_reject_mismatched_inputs_and_ledger(self):
        s,d=self.export(calibration(),"sample")
        self.lookup(s,d,-1,0,error="outside")
        self.lookup(s,d,0,2,error="outside")
        manifest=d/"provenance.json"
        original=manifest.read_text()
        row=json.loads(original)
        row["plane_rows"][3]["start"]+=1
        manifest.write_text(json.dumps(row))
        self.lookup(s,d,3,1,error="ledger")
        manifest.write_text(original)
        ppm=d/"color.ppm"
        modified=ppm.read_bytes()[:-1]+bytes([5])
        ppm.write_bytes(modified)
        self.lookup(s,d,16,1,error="digest")
        row=json.loads(original)
        row["outputs"]["color.ppm"]=hashlib.sha256(modified).hexdigest()
        manifest.write_text(json.dumps(row))
        self.lookup(s,d,16,1,error="exported pixel")
        s.write_bytes(calibration(2))
        self.lookup(s,d,1,0,error="source digest")
