import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.dont_write_bytecode = True
from test import ROOT, cli, smf, note
from smf import parse
from mapping_sheet import prepare, mapping_csv, kit_csv


class PrepareTests(unittest.TestCase):
    def test_matching_and_reuse(self):
        notes = smf([note(0,24,90),note(1,24,0),note(2,42,60,0xA9),note(3,25,40,0xA9)])
        track = parse(notes)[2][0]
        src = {24:"ＳＮＡＲＥ  DRY",42:"Hat",25:'Metal, hit'}
        target = {8:"snare dry",9:"Snare   Dry",81:"metal, HIT",102:"Tick"}
        form, rows = prepare(track,10,src,target,({},{}),True)
        self.assertEqual([r["reason"] for r in rows], ["ambiguous-name","unique-name","unmatched"])
        self.assertEqual(rows[0]["candidates"],[8,9])
        self.assertEqual(rows[1]["pressures"],1)
        parsed = list(csv.DictReader(io.StringIO(form.decode())))
        self.assertEqual(parsed[1]["source_name"],"Metal, hit")
        self.assertEqual([r["target"] for r in parsed],["","81",""])
        old = ({24:8,25:81,42:102},{24:{"source_name":"Other"},25:{"target_name":"Brass"}})
        _, rows = prepare(track,10,src,target,old,True)
        self.assertEqual([r["reason"] for r in rows],["changed-source-name","changed-target-name","reused"])
        del target[102]
        _, rows = prepare(track,10,src,target,old,True)
        self.assertEqual(rows[2]["reason"],"target-absent")

    def test_prepare_edit_convert_reuse_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            base = ["prepare",ROOT/"samples/overlap.mid","--track",2,"--channel",10,
                    "--source-kit",ROOT/"samples/session-kit.csv","--target-kit",ROOT/"samples/pedal-kit.csv"]
            draft = d/"draft.csv"
            code, data, _ = cli(*base,"--output",draft)
            self.assertEqual(code,0)
            self.assertEqual(json.loads(data)["unresolved"],1)
            self.assertEqual(cli(*base,"--output",draft)[0],1)
            self.assertEqual(mapping_csv(draft,draft=True)[0],{24:36,26:38,42:42})
            args = ["convert",ROOT/"samples/overlap.mid","--track",2,"--channel",10,
                    "--map",draft,"--output",d/"fixed.mid"]
            code, _, message = cli(*args)
            self.assertEqual(code,1)
            self.assertIn("source 44 needs a target",message)
            self.assertFalse((d/"fixed.mid").exists())
            draft.write_text(draft.read_text().replace("44,,Tight Foot,", "44,44,Tight Foot,Pedal Hi-Hat"))
            self.assertEqual(cli(*args)[0],0)
            base[1] = ROOT/"samples/adjacent.mid"
            code, data, _ = cli(*base,"--reuse",draft,"--output",d/"next.csv")
            self.assertEqual(code,0)
            self.assertEqual({row["reason"] for row in json.loads(data)["keys"]},{"reused"})

    def test_sparse_draft_kit_validation_and_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            p = d/"bad.csv"
            for text in ["key,name\n1,\n","key,name\n5,Hat\n5,Bass\n","key,name\n128,Hat\n"]:
                p.write_text(text)
                with self.assertRaises(ValueError):
                    kit_csv(p)
            p.write_text("source,target\n24,\n24,36\n")
            with self.assertRaises(ValueError):
                mapping_csv(p,draft=True)
            code, _, _ = cli("prepare",ROOT/"samples/overlap.mid","--channel",11,"--track",2,"--output",d/"none.csv")
            self.assertEqual(code,1)
            self.assertFalse((d/"none.csv").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
