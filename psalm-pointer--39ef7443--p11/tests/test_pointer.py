import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from editions import MIDI, gabc, readback
from pointer import load, select, verify
from underlay import InputError, read_json, syllables, tone_data, verse_data


def cli(*args):
    return subprocess.run([sys.executable,str(ROOT/"pointer.py"),*map(str,args)],cwd=ROOT,
                          capture_output=True,text=True)


class Pointer(unittest.TestCase):
    def state(self, name="dawn",tone="river"):
        return load(ROOT/"examples"/f"{name}.json",ROOT/"tones"/f"{tone}.json")

    def test_hand_calculation(self):
        _, rows = select(self.state(),None)
        self.assertEqual([(r["i"],r["notes"]) for r in rows["mediant"] if r["role"]=="accent"],[(9,"i")])
        self.assertEqual([r["notes"] for r in rows["termination"][-3:]],["g","h","f"])
        _, alt = select(self.state(tone="arches"),None)
        self.assertEqual([r["text"] for r in alt["termination"] if r["role"]=="accent"],["hand","wa"])
        self.assertEqual(rows["mediant"],alt["mediant"])

    def test_tie_and_revision(self):
        state = self.state("fork")
        self.assertEqual([f.accents for f in state[4]["termination"]],[(3,),(4,),(5,)])
        with self.assertRaisesRegex(InputError,"tied"):
            select(state,None)
        for pick in ("0,5","1,4","0,1","abc","1,1,2"):
            with self.subTest(pick=pick), self.assertRaises(InputError):
                select(state,pick)
        _, chosen = select(state,"1,3")
        _, revised = select(self.state("revised"),None)
        self.assertEqual(chosen["mediant"], revised["mediant"])
        self.assertEqual([r["notes"] for r in chosen["termination"]],[r["notes"] for r in revised["termination"]])
        self.assertEqual(revised["termination"][3]["role"],"preparation")
        self.assertIn("still",revised["termination"][3]["lock"])

    def test_readback(self):
        _, rows = select(self.state(),None)
        s = gabc("Morning",rows)
        title, parts = readback(s)
        self.assertEqual(title,"Morning")
        self.assertEqual(parts["mediant"][-2:],[(9,"riv","i"),(9,"er,","h")])
        self.assertEqual(parts["mediant"][1],(2,"dawn","gh"))
        for bad in [s.replace("(;)",""),s+"x",s.replace("(gh)","(q)")]:
            with self.assertRaises(InputError):
                readback(bad)

    def test_invalid_inputs(self):
        for value in ("","*","ho--ly","la(g)","$head","a %b","word\u202esecret", " ".join(["la"]*65)):
            with self.subTest(value=value),self.assertRaises(InputError):
                syllables(value,"mediant")
        with self.assertRaisesRegex(InputError,"short by 1"):
            self.state("short")
        for patch in ({"tenor":"z"},{"intonation":["a"]*5},{"mediant":{"preparation":[],"accents":[["ij","h"]]}},
                      {"name":"bad;\n%%"},{"unknown":"key"}):
            tone = read_json(ROOT/"tones/river.json")
            tone.update(patch)
            with self.assertRaises(InputError):
                tone_data(tone)
        data = read_json(ROOT/"examples/revised.json")
        data["locks"] *= 2
        with self.assertRaisesRegex(InputError,"duplicate"):
            verse_data(data)

    def test_cli_editions_and_edit_detection(self):
        with TemporaryDirectory() as d:
            out = Path(d)/"song"
            result = cli("point","examples/dawn.json","--out",out)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(cli("point","examples/dawn.json","--out",out).returncode,2)
            self.assertEqual(cli("verify",out).returncode,0)
            with wave.open(str(out/"practice.wav")) as sample:
                self.assertEqual(sample.getnchannels(),1)
                self.assertEqual(sample.getnframes()/sample.getframerate(),7.19)
            self.assertEqual(MIDI["j"],72)
            score = out/"score.gabc"
            correct = score.read_text()
            score.write_text(correct.replace("riv(i)er,", "riv(i) er,"))
            self.assertEqual(cli("verify",out).returncode,2)
            score.write_text(correct)
            ledger = out/"underlay.json"
            data = json.loads(ledger.read_text())
            data["underlay"]["termination"][-1]["notes"] = "k"
            ledger.write_text(json.dumps(data))
            self.assertEqual(cli("verify",out).returncode,2)

    def test_failures_without_partial_editions(self):
        with TemporaryDirectory() as d:
            out = Path(d)/"song"
            for name, why in (("short","short by"),("fork","tied")):
                result = cli("point",f"examples/{name}.json","--out",out)
                self.assertEqual(result.returncode,2)
                self.assertIn(why,result.stderr)
                self.assertFalse(out.exists())


if __name__=="__main__":
    unittest.main()
