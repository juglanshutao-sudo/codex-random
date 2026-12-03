import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fontTools.ttLib import TTFont
from palette_cast import AuditError, audit

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT/'samples/soundings.ttf'

class TestAudit(unittest.TestCase):
    def mutated(self,tag,offset,fmt,value):
        data=bytearray(FONT.read_bytes())
        with TTFont(io.BytesIO(data)) as font:
            start=font.reader.tables[tag].offset
        struct.pack_into('>'+fmt,data,start+offset,value)
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path=Path(folder.name)/'test.ttf'
        path.write_bytes(data)
        return path

    def test_shared_ranges_and_straight_rgba(self):
        result=audit(FONT)
        self.assertEqual(result['counts']['layer_references'],8)
        self.assertEqual(result['counts']['layer_records'],6)
        self.assertEqual([u['base_gid'] for u in result['slots'][0]['uses']],[1,3])
        self.assertEqual([u['base_gid'] for u in result['slots'][2]['uses']],[2])
        self.assertEqual(result['glyphs'][0]['layers'][1]['colors'][0]['rgba'],'#DD963ACC')
        self.assertEqual(result['slots'][4]['colors'][0]['record'],result['slots'][0]['colors'][1]['record'])
        self.assertEqual([x['record'] for x in result['foreground_uses']],[2,2])
        self.assertEqual(result['unused_slots'],[3,4])

    def test_all_selectors(self):
        for glyph in ('gid:2','U+E701','shoal'):
            r=audit(FONT,glyph,1,1)
            self.assertEqual([b['name'] for b in r['glyphs']],['shoal'])
            self.assertEqual(r['slots'][0]['name'],'Lens')
            self.assertEqual([u['base'] for u in r['slots'][0]['uses']],['sound','shoal','beacon'])
            self.assertEqual(r['unused_slots'],[3,4])
        self.assertEqual(audit(FONT,slot=4)['glyphs'],[])

    def test_shared_physical_record_and_roundtrip(self):
        result = audit(FONT,record=4)
        self.assertEqual([(p['palette'],p['slot']) for p in result['positions']],[(0,4),(1,0)])
        self.assertEqual(result['uses_by_slot'][4],[])
        self.assertEqual([x['base'] for x in result['uses_by_slot'][0]],['sound','beacon'])
        with tempfile.TemporaryDirectory() as tmp, TTFont(FONT) as font:
            rebuilt = Path(tmp)/'roundtrip.ttf'
            font.save(rebuilt)
            logical = audit(rebuilt, palette=1, slot=0)['slots'][0]['colors'][0]
            r = audit(rebuilt, record=logical['record'])
            self.assertIn((1,0),[(p['palette'],p['slot']) for p in r['positions']])
            self.assertEqual(r['rgba'],result['rgba'])
        for args in ({'record':-1}, {'record':999}, {'record':0,'glyph':'sound'}):
            with self.assertRaises(AuditError): audit(FONT,**args)

    def test_unreachable_record(self):
        r=audit(self.mutated('COLR',14+12+4,'H',1))
        self.assertEqual(r['unreachable_layer_records'],[5])

    def test_cpal0_optional_arrays(self):
        r=audit(self.mutated('CPAL',0,'H',0))
        self.assertIsNone(r['palettes'][0]['name'])
        self.assertEqual(r['slots'][0]['colors'][1]['rgba'],'#E7DDBCFF')
        self.assertIsNone(audit(self.mutated('CPAL',24,'I',0))['slots'][1]['name'])

    def test_actionable_bad_inputs(self):
        for tag,off,fmt,val,msg in [('COLR',0,'H',1,'COLR.version'),('CPAL',0,'H',2,'CPAL.version'),
            ('COLR',14+4,'H',100,'numLayers'),('COLR',14+6,'H',1,'glyphID'),
            ('COLR',32,'H',10,'glyphID'),('COLR',34,'H',5,'paletteIndex'),('CPAL',14,'H',5,'colorRecordIndices'),
            ('CPAL',8,'I',100000,'colorRecords'),('CPAL',24,'I',100000,'paletteEntryLabels')]:
            with self.subTest(tag=tag,off=off):
                with self.assertRaisesRegex(AuditError,msg):
                    audit(self.mutated(tag,off,fmt,val))
        for args in [('U+NO',None,None),(None,2,None),(None,None,-1)]:
            with self.assertRaisesRegex(AuditError,'selection'):
                audit(FONT,*args)

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/'palette_cast.py')]
        good=subprocess.run(cmd+[str(FONT),'--json'],capture_output=True)
        self.assertEqual(good.returncode,0)
        self.assertEqual(json.loads(good.stdout)['schema'],1)
        bad=subprocess.run(cmd+[str(FONT),'--slot','-1','--json'],capture_output=True)
        self.assertEqual(bad.returncode,2)
        self.assertEqual(bad.stdout,b'')
        self.assertIn(b'selection.slot',bad.stderr)
