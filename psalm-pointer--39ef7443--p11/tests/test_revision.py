import csv
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
import wave

from test_pointer import ROOT, cli


def revised(parent,out,positions=(5,),half="termination",reason="Carry the final word."):
    return cli("revise",parent,"--half",half,"--accents",*map(str,positions),"--reason",reason,"--out",out)


class Revision(unittest.TestCase):
    def test_replay_repoint_history_and_rebuild_from_sources(self):
        with TemporaryDirectory() as d:
            first,child,third,rebuilt = (Path(d)/x for x in ("first","child","third","rebuilt"))
            self.assertEqual(cli("point","examples/fork.json","--pick","1,2","--out",first).returncode,0)
            before = (first/"underlay.json").read_bytes()
            self.assertEqual(revised(first,child).returncode,0)
            self.assertEqual(cli("verify",child,"--parent",first).returncode,0)
            self.assertEqual(revised(child,third,(3,)).returncode,0)
            self.assertEqual(cli("verify",third,"--parent",child).returncode,0)
            self.assertEqual(cli("verify",third,"--parent",first).returncode,2)
            ledger = json.loads((third/"underlay.json").read_text())
            self.assertEqual(len(ledger["revisions"]),2)
            self.assertEqual(ledger["revisions"][0]["changes"][-1]["after"],["accent","hf"])
            self.assertEqual(ledger["underlay"]["mediant"],json.loads(before)["underlay"]["mediant"])
            self.assertEqual(before,(first/"underlay.json").read_bytes())
            self.assertEqual(cli("point",third/"verse.json","--tone",third/"tone.json","--out",rebuilt).returncode,0)
            for f in ("practice.wav","score.gabc","score.svg"):
                self.assertEqual((third/f).read_bytes(),(rebuilt/f).read_bytes())

    def test_impossible_legacy_and_lower_rank_revisions(self):
        with TemporaryDirectory() as d:
            d = Path(d)
            self.assertEqual(revised(ROOT/"demo/dawn",d/"valid",(9,)).returncode,0)
            self.assertEqual(cli("verify",d/"valid","--parent",ROOT/"demo/dawn").returncode,0)
            for positions in ((8,),(99,),(9,9),(6,)):
                result = revised(ROOT/"demo/dawn",d/"bad",positions)
                self.assertEqual(result.returncode,2)
                self.assertFalse((d/"bad").exists())
            self.assertEqual(cli("point","examples/revised.json","--out",d/"locked").returncode,0)
            self.assertIn("existing preparation lock",revised(d/"locked",d/"bad",(4,)).stderr)
            data = json.loads((ROOT/"examples/fork.json").read_text())
            data["mediant"] = "The *light *now *turns."
            data["termination"] = "and we *hold ?still *light."
            source = d/"input.json"
            source.write_text(json.dumps(data))
            self.assertEqual(cli("point",source,"--pick","2,1","--out",d/"original").returncode,0)
            self.assertEqual(revised(d/"original",d/"selected",(4,)).returncode,0)
            child = json.loads((d/"selected"/"underlay.json").read_text())
            self.assertEqual([r["i"] for r in child["underlay"]["termination"] if r["role"]=="accent"],[4])
            self.assertEqual([r["i"] for r in child["underlay"]["mediant"] if r["role"]=="accent"],[4])
            self.assertEqual(len(child["verse"]["locks"]),2)
            self.assertEqual(cli("verify",d/"selected","--parent",d/"original").returncode,0)

    def test_new_source_files_checked(self):
        with TemporaryDirectory() as d:
            out = Path(d)/"child"
            self.assertEqual(revised(ROOT/"demo/dawn",out,(9,)).returncode,0)
            for f in ("verse.json","tone.json"):
                path = out/f
                orig = path.read_bytes()
                path.write_bytes(b"{}")
                self.assertIn(f,cli("verify",out).stderr)
                path.unlink()
                self.assertIn(f,cli("verify",out).stderr)
                path.write_bytes(orig)

    def test_drill_cycles_pitch_and_echo_timing(self):
        with TemporaryDirectory() as d:
            out = Path(d)/"loop"
            args = ("drill",ROOT/"demo/dawn","--half","termination","--repeat","2","--speed","80","--transpose","-5","--echo","--out",out)
            self.assertEqual(cli(*args).returncode,0)
            self.assertEqual(cli(*args).returncode,2)
            with (out/"cues.tsv").open() as f:
                cues = list(csv.DictReader(f,delimiter="\t"))
            notes = [r for r in cues if r["event"]=="note"]
            self.assertEqual([int(r["midi"]) for r in notes[:10]],[64]*7+[62,64,60])
            self.assertEqual([int(r["syllable"]) for r in notes],list(range(1,11))*2)
            echoes = [r for r in cues if r["event"]=="sing_alone"]
            self.assertEqual(len(echoes),2)
            with wave.open(str(out/"drill.wav")) as f:
                self.assertEqual(f.getnframes(),int(cues[-1]["end_frame"]))
                for r in echoes:
                    f.setpos(int(r["start_frame"]))
                    count = int(r["end_frame"])-int(r["start_frame"])
                    self.assertEqual(f.readframes(count),bytes(2*count))
            for key,value in (("--repeat","7"),("--speed","49"),("--transpose","13")):
                path=Path(d)/"invalid"
                self.assertEqual(cli("drill",ROOT/"demo/dawn","--half","mediant",key,value,"--out",path).returncode,2)
                self.assertFalse(path.exists())
