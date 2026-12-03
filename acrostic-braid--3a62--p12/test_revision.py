import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from letters import EXAMPLES,pretty,read


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RevisionTests(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.path=self.root/"work.json"
        self.cli("new","--from","blank","--head","山河","--tail","近远")
        self.cli("write","a"," 山色 深近。","水 岸","雾")
        self.cli("write","b","河声渐远。","风","雨")
        self.cli("budget","雾","1")
        self.cli("solve")
        self.cli("export",self.root/"prior","--text-only")

    def cli(self,cmd,*args,expect=0):
        res=subprocess.run([sys.executable,str(EXAMPLES.parent/"letters.py"),cmd,str(self.path),
                            *map(str,args)],capture_output=True,text=True)
        self.assertEqual(res.returncode,expect,res.stdout+res.stderr)
        return res

    def snapshot(self):
        return digest(self.path),{p.name:digest(p) for p in (self.root/"prior").iterdir()}

    def test_separators_rejected_in_all_single_line_fields(self):
        for sep in ("\u2028","\u2029"):
            calls=[("write","a","山色"+sep+"江声近。","水","雾"),("meta","--title","书"+sep+"名"),
                   ("meta","--address","给"+sep+"你"),("meta","--signature","我"+sep+"写"),
                   ("write","a","山色近。","水"+sep+"岸","雾"),("write","a","山色近。","水","早"+sep+"雾"),
                   ("budget","早"+sep+"雾","off"),("messages","山"+sep+"河","近远")]
            for args in calls:
                with self.subTest(args=args):
                    before=self.snapshot()
                    self.cli(*args,expect=2)
                    self.assertEqual(before,self.snapshot())
        out=(self.root/"prior"/"letter.txt").read_text()
        self.assertEqual([x for x in out.splitlines() if x.strip()][1:],[" 山色 深近。","河声渐远。"])

    def test_key_identity_and_valid_internal_spaces(self):
        for args in (("write","a","山色近。"," 水","雾"),("write","a","山色近。","水 ","雾"),
                     ("write","a","山色近。","水","雾\u3000"),("budget","雾 ","0"),("budget","雾 ","off"),
                     ("write","a","山色近。","Ａ","雾"),("budget","e\u0301","1")):
            with self.subTest(args=args):
                before=self.snapshot()
                self.cli(*args,expect=2)
                self.assertEqual(before,self.snapshot())
        self.assertEqual(read(self.path)["bank"][0]["image"],"水 岸")
        self.assertEqual(read(self.path)["bank"][0]["text"]," 山色 深近。")

    def test_hand_edited_input_rejected_without_mutating_any_edition(self):
        pristine=self.path.read_text()
        d=json.loads(pristine)
        values=[]
        for sep in ("\u2028","\u2029"):
            d["bank"][0]["text"]="山色"+sep+"近。"
            values.append(pretty(d))
        for field,value in (("image","水 岸 "),("tags",["雾 "])):
            d=json.loads(pristine)
            d["bank"][1][field]=value
            values.append(pretty(d))
        d=json.loads(pristine)
        d["budgets"]["雾 "]=2
        values.extend([pretty(d),pristine.replace('"雾": 1','"雾": 0, "雾": 1')])
        for raw in values:
            with self.subTest(raw=raw):
                self.path.write_text(raw)
                before=self.snapshot()
                self.cli("solve",expect=2)
                self.cli("export",self.root/"next","--text-only",expect=2)
                self.assertEqual(before,self.snapshot())
                self.assertFalse((self.root/"next").exists())
        self.path.write_text(pristine)
        self.cli("show")


if __name__=="__main__":
    unittest.main()
