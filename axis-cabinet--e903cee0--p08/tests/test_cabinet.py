import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cabinet import FontError, directory, display_name, inspect_font, map_location

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures/NotoSansArmenian-VF.ttf"
DATA = FIXTURE.read_bytes()


def with_tables(**replaced):
    # Reassemble only metadata tables as minimal parser inputs. These test
    # records never stand in for the licensed release font in oracle checks.
    source = directory(DATA)
    tables = {tag: bytes(source[tag].data) for tag in (b"fvar", b"avar", b"name")}
    for text, blob in replaced.items():
        if blob is None:
            del tables[text.encode()]
        else:
            tables[text.encode()] = blob
    top = struct.pack(">4s4H", b"OTTO",len(tables),0,0,0)
    records, content = b"", b""
    for tag, blob in tables.items():
        offset = 12 + len(tables)*16 + len(content)
        records += struct.pack(">4sIII",tag,0,offset,len(blob))
        content += blob
    return top + records + content


def altered(tag, offset, fmt, *args):
    blob = bytearray(directory(DATA)[tag.encode()].data)
    struct.pack_into(">"+fmt,blob,offset,*args)
    return with_tables(**{tag: blob})


def runcli(*args):
    return subprocess.run([sys.executable,str(ROOT/"axis_cabinet.py"),*args],capture_output=True,text=True)


class CabinetTests(unittest.TestCase):
    def test_nonlinear_and_endpoint(self):
        report = inspect_font(DATA)
        self.assertEqual(report["findings"], [])
        w,d = map_location(report,{"wght":250,"wdth":120})
        self.assertEqual((w["normalized"],w["mapped"]),(-.5,-.6484375))
        self.assertEqual((d["design"],d["mapped"],d["clamped"]), (100,0,True))
        self.assertTrue(map_location(report,{})[0]["defaulted"])

    def test_identity_and_empty_map(self):
        for d in (with_tables(avar=None),with_tables(avar=struct.pack(">6H",1,0,0,2,0,0))):
            report=inspect_font(d)
            self.assertEqual(report["findings"],[])
            self.assertEqual(map_location(report,{"wght":250})[0]["mapped"],-.5)

    def test_avar_unsafe(self):
        for data,code in ((altered("avar",10,"h",-16383),"avar-anchors"),
                          (altered("avar",14,"h",-16384),"avar-order"),
                          (altered("avar",10,"h",-16385),"avar-range")):
            report=inspect_font(data)
            self.assertIn(code,{f["code"] for f in report["findings"]})
            with self.assertRaisesRegex(FontError,"mapping unavailable"):
                map_location(report,{})

    def test_fvar_bounds_and_names(self):
        for offset,fmt,value,code in [(16+18,"H",1,"name-id-range"),(16+18,"H",32764,"missing-name"),
                                       (16+4,"i",500*65536,"axis-range"),(16+40+4,"i",0,"instance-range")]:
            report=inspect_font(altered("fvar",offset,fmt,value))
            self.assertIn(code,{f["code"] for f in report["findings"]})

    def test_default_and_duplicate(self):
        blob=bytearray(directory(DATA)[b"fvar"].data)
        self.assertEqual(inspect_font(DATA)["default_instance_record"],3)
        struct.pack_into(">i",blob,56+3*12+4,200*65536)
        report=inspect_font(with_tables(fvar=blob))
        self.assertIsNone(report["default_instance_record"])
        self.assertIn("duplicate-instance-coordinates",{f["code"] for f in report["findings"]})

    def test_optional_postscript(self):
        blob=bytearray(directory(DATA)[b"fvar"].data)
        struct.pack_into(">H",blob,14,14)
        rows=b"".join(blob[i:i+12]+struct.pack(">H",6 if i==92 else 65535)
                      for i in range(56,len(blob),12))
        report=inspect_font(with_tables(fvar=blob[:56]+rows))
        self.assertEqual(report["instances"][3]["ps_name_id"],6)
        self.assertEqual(report["findings"],[])

    def test_name_v1_language_tag(self):
        # Separate platform/encoding/language records preserve both translations.
        base=inspect_font(DATA)["axes"][0]["name_id"]
        strings=["Weight","Graisse","fr-CA"]
        blobs=[s.encode("utf-16-be") for s in strings]
        pos=[0,len(blobs[0]),len(blobs[0])+len(blobs[1])]
        header=struct.pack(">3H",1,2,36)
        recs=b"".join(struct.pack(">6H",3,1,lang,base,len(blobs[i]),pos[i])
                      for i,lang in enumerate([1033,32768]))
        name=header+recs+struct.pack(">3H",1,len(blobs[2]),pos[2])+b"".join(blobs)
        r=inspect_font(with_tables(name=name))
        self.assertEqual(display_name(r,base,"fr"),"Graisse")
        self.assertEqual(display_name(r,base,"ja"),"Weight")
        self.assertEqual(r["names"][base][1]["language"],"fr-CA")

    def test_truncation_version_ambiguity(self):
        for data in (b"",DATA[:500],with_tables(fvar=None),altered("avar",0,"H",2),
                     altered("avar",6,"H",1), altered("fvar",36,"4s",b"wght"),
                     altered("name",4,"H",0), altered("fvar",14,"H",8)):
            with self.assertRaises(FontError):
                inspect_font(data)

    def test_design_axis_tag_syntax(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tag.ttf"
            for tag in ("A=1!", "1Ab1", "A B ", "    "):
                path.write_bytes(altered("fvar", 16, "4s", tag.encode("ascii")))
                result = runcli("audit", path, "--strict", "--json")
                self.assertEqual(result.returncode, 1, (tag, result.stdout))
                self.assertIn("axis-tag", {f["code"] for f in json.loads(result.stdout)})
            for tag in ("wght", "Ab12", "A123", "Z   ", "AB  "):
                path.write_bytes(altered("fvar", 16, "4s", tag.encode("ascii")))
                self.assertEqual(runcli("audit", path, "--strict").returncode, 0)
                result = runcli("map", path, tag + "=250", "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)[0]["mapped"], -0.6484375)

    def test_end_to_end(self):
        result=runcli("map",FIXTURE,"wdth=85","--instance","6","--json")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual([r["design"] for r in json.loads(result.stdout)], [700,85])
        for args in [("map",FIXTURE,"wght=inf"),("map",FIXTURE,"wght=1","wght=2"),
                     ("map",FIXTURE,"FOOO=3"),("map",FIXTURE,"--instance","-1")]:
            result=runcli(*args)
            self.assertEqual(result.returncode,2)
            self.assertNotIn("Traceback",result.stderr)
        self.assertEqual(runcli("audit",FIXTURE,"--strict").returncode,0)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"damaged.ttf"
            path.write_bytes(altered("fvar",34,"H",1))
            result=runcli("audit",path,"--json")
            self.assertEqual(result.returncode,1)
            self.assertEqual(json.loads(result.stdout)[0]["code"],"name-id-range")
            path.write_bytes(DATA[:120])
            result=runcli("audit",path,"--json")
            self.assertEqual(result.returncode,2)
            self.assertIn("error",json.loads(result.stderr))
