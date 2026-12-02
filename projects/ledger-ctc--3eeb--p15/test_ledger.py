import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from ctc import collapse, forced_path, prefix_beam, sequence_log_mass
from evaluate import edit_events
from ledger import decode, load_model, publish, save_model
from tones import features, read_wave, synthesize, train

ROOT = Path(__file__).resolve().parent


class Algorithms(unittest.TestCase):
    def test_exhaustive_paths(self):
        rng = np.random.default_rng(9960)
        for t in (1,2,4,6):
            p = rng.dirichlet([.6,.6,.6], size=t)
            exact, best = {}, {}
            for path in itertools.product(range(3), repeat=t):
                k = collapse(path)
                value = math.prod(p[i,c] for i,c in enumerate(path))
                exact[k] = exact.get(k,0) + value
                best[k] = max(best.get(k,0), value)
            got = dict(prefix_beam(p, width=1024))
            self.assertEqual(set(got), set(exact))
            for k in exact:
                self.assertAlmostEqual(math.exp(got[k]), exact[k])
                self.assertAlmostEqual(math.exp(sequence_log_mass(p,k)),exact[k])
                path = forced_path(p,k)
                self.assertEqual(collapse(path),k)
                self.assertAlmostEqual(np.prod(p[np.arange(t),path]),best[k])

    def test_zero_entries_and_repeat(self):
        p = np.array([[0.,1.], [1.,0.], [0.,1.]])
        self.assertEqual(prefix_beam(p), [((1,1),0)])
        self.assertEqual(forced_path(p, (1,1)).tolist(), [1,0,1])
        with self.assertRaises(ValueError):
            forced_path(p, (1,1,1))
        with self.assertRaises(ValueError):
            forced_path(p, ())

    def test_greedy_misses_combined_mass(self):
        p = np.array([[.55,.45],[.55,.45]])
        self.assertEqual(collapse(p.argmax(1)), ())
        self.assertEqual(prefix_beam(p)[0][0], (1,))

    def test_impossible_and_pruned_mass(self):
        p = np.array([[.5,.5],[.5,.5]])
        self.assertEqual(sequence_log_mass(p,(1,1)), -math.inf)
        score = dict(prefix_beam(p,1))[(1,)] if (1,) in dict(prefix_beam(p,1)) else None
        self.assertLess(math.exp(score) if score is not None else 0., math.exp(sequence_log_mass(p,(1,))))
        self.assertAlmostEqual(math.exp(sequence_log_mass(p,(1,))),.75)

    def test_edits(self):
        self.assertEqual(edit_events("CCDGA","CCDA"), ["G>-"])
        self.assertEqual(edit_events("CDE","CADE"), ["->A"])
        self.assertEqual(edit_events("CCG","CDG"), ["C>D"])

    def test_probability_validation(self):
        for p in ([[.1,.1]],[[0.,float("nan")]],[[1.2,-.2]]):
            with self.assertRaises(ValueError):
                prefix_beam(p)


class Workflow(unittest.TestCase):
    def cli(self, *args, ok=True, umask=-1):
        res = subprocess.run([sys.executable,str(ROOT/"ledger.py"),*map(str,args)],capture_output=True,text=True,umask=umask)
        self.assertEqual(res.returncode, 0 if ok else 2, res.stderr)
        self.assertNotIn("Traceback",res.stderr)
        return res

    def test_reopen_model_and_audio(self):
        import csv
        import io
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            folder = Path(d)
            m,w,f,j = (folder/name for name in ("m.json","a.wav","f.csv","d.json"))
            self.cli("train",m)
            self.cli("synth","CCEGA",w)
            self.cli("decode",m,w,"--frames",f,"--json",j,"--top",4)
            result = json.loads(j.read_text())
            self.assertEqual(result["candidates"][0]["notes"],"CCEGA")
            self.assertEqual(result["status"],"decoded")
            rows = list(csv.DictReader(io.StringIO(f.read_text())))
            self.assertEqual(len(rows), result["frames"])
            self.assertEqual(len(result["candidates"]),4)
            with_check=json.loads(self.cli("decode",m,w,"--check-notes","Ca").stdout)
            self.assertEqual(with_check["checked_score"]["notes"],"CA")
            target=with_check["checked_score"]
            self.assertEqual(target["possible"],target["exact_log_mass"] is not None)
            if target["possible"]:
                self.assertEqual("".join(s["label"] for s in target["alignment"] if s["label"]!="_"),"CA")
            impossible=json.loads(self.cli("decode",m,w,"--check-notes","C"*500).stdout)["checked_score"]
            self.assertFalse(impossible["possible"])
            for row in rows:
                self.assertAlmostEqual(sum(float(row[c]) for c in result["labels"]),1)
            self.assertEqual("".join(s["label"] for s in result["alignment"] if s["label"]!="_"),"CCEGA")
            digest = m.read_bytes()
            self.cli("decode",m,w,"--json",m,ok=False)
            self.assertEqual(m.read_bytes(),digest)

    def test_weight_reload(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            dst=Path(d)/"model"
            model=train(1256,16)
            save_model(dst,model,1256,16)
            loaded,_=load_model(dst)
            x=features(synthesize("CD",7912)[0])
            np.testing.assert_array_equal(model.posteriors(x),loaded.posteriors(x))
            dst.write_text('{"format": "junk"}')
            with self.assertRaises(ValueError):
                load_model(dst)

    def test_silence_and_partial_frame(self):
        model,_=load_model(ROOT/"examples/frame-model.json")
        report,_,_,_=decode(model,np.zeros(321),24,2)
        self.assertEqual(report["status"],"review")
        self.assertIn("no_note_hypothesis",report["reasons"])
        self.assertEqual(report["alignment"][-1]["end_s"],321/8000)

    def test_export_group_preserves_existing_results(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            folder = Path(d)
            first = folder / "existing"
            first.write_bytes(b"previous report")
            for bad in (folder/"missing"/"out", folder):
                self.cli("decode",ROOT/"examples/frame-model.json",ROOT/"examples/repeat.wav",
                         "--frames",first,"--json",bad,"--force",ok=False)
                self.assertEqual(first.read_bytes(), b"previous report")
                self.cli("synth","GGCC",first,"--truth",bad,"--force",ok=False)
                self.assertEqual(first.read_bytes(), b"previous report")

    def test_existing_destination_requires_explicit_replacement(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            folder = Path(d)
            first, second = folder/"export.wav", folder/"reference.json"
            second.write_bytes(b"old truth")
            self.cli("synth","GGCC",first,"--truth",second,ok=False)
            self.assertEqual(list(folder.iterdir()),[second])
            self.assertEqual(second.read_bytes(),b"old truth")
            self.cli("synth","GGCC",first,"--truth",second,"--force")
            self.assertEqual(json.loads(second.read_text())["notes"],"GGCC")
            original = first.read_bytes()
            self.cli("synth","C",first,ok=False)
            self.assertEqual(first.read_bytes(),original)

    @unittest.skipUnless(os.name == "posix", "POSIX permission bits and umask")
    def test_create_and_replace_permissions_through_cli(self):
        for mask in (0o022, 0o077):
            with self.subTest(umask=oct(mask)), TemporaryDirectory(dir=ROOT/".scratch") as d:
                folder = Path(d)
                model, wav, truth, frames, report = [folder / name for name in
                    ("model.json", "score.wav", "truth.json", "frames.csv", "report.json")]
                commands = [
                    (("train", model, "--phrases", 8), [(model, 0o600)]),
                    (("synth", "CC", wav, "--truth", truth), [(wav, 0o660), (truth, 0o751)]),
                    (("decode", model, wav, "--frames", frames, "--json", report),
                     [(frames, 0o600), (report, 0o664)]),
                ]
                for command, outputs in commands:
                    self.cli(*command, umask=mask)
                    created = {}
                    for path, mode in outputs:
                        self.assertEqual(path.stat().st_mode & 0o777, 0o666 & ~mask)
                        created[path] = path.read_bytes()
                        path.write_bytes(b"old")
                        path.chmod(mode)
                    self.cli(*command, "--force", umask=mask)
                    for path, mode in outputs:
                        self.assertEqual(path.stat().st_mode & 0o777, mode)
                        self.assertEqual(path.read_bytes(), created[path])

    def test_aliases_are_rejected_even_with_force(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            folder = Path(d)
            model = folder/"model"
            model.write_bytes((ROOT/"examples/frame-model.json").read_bytes())
            alias = folder/"model-alias"
            os.link(model,alias)
            self.cli("decode",model,ROOT/"examples/repeat.wav","--json",alias,"--force",ok=False)
            alias.unlink()
            alias.symlink_to(model)
            self.cli("synth","C",alias,"--force",ok=False)
            self.assertTrue(alias.is_symlink())
            self.assertEqual(model.read_bytes(),(ROOT/"examples/frame-model.json").read_bytes())

    def test_second_publish_failure_rolls_back(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            first, second = Path(d)/"one", Path(d)/"two"
            second.write_bytes(b"previous second")
            second.chmod(0o604)
            second_mode = second.stat().st_mode
            real_replace = os.replace
            def fail_second(src,dst):
                if dst == second:
                    raise PermissionError("injected second destination error")
                real_replace(src,dst)
            for previous in (None,b"previous first"):
                if previous is not None:
                    first.write_bytes(previous)
                    first.chmod(0o750)
                    first_mode = first.stat().st_mode
                with patch("ledger.os.replace",side_effect=fail_second), self.assertRaises(PermissionError):
                    publish([(first,b"updated"),(second,b"another")],force=True)
                expected = {second} if previous is None else {first,second}
                self.assertEqual(set(Path(d).iterdir()),expected)
                self.assertEqual(second.read_bytes(),b"previous second")
                self.assertEqual(second.stat().st_mode, second_mode)
                if previous is not None:
                    self.assertEqual(first.read_bytes(),previous)
                    self.assertEqual(first.stat().st_mode, first_mode)

    def test_late_collision_preserves_other_writer(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            first, second = Path(d)/"one", Path(d)/"two"
            real_link = os.link
            def racing_link(src,dst):
                if dst == second:
                    second.write_bytes(b"another writer")
                real_link(src,dst)
            with patch("ledger.os.link", side_effect=racing_link), self.assertRaises(FileExistsError):
                publish([(first,b"first"),(second,b"second")])
            self.assertEqual(list(Path(d).iterdir()),[second])
            self.assertEqual(second.read_bytes(),b"another writer")

    def test_invalid_recording(self):
        with TemporaryDirectory(dir=ROOT/".scratch") as d:
            path=Path(d)/"bad.wav"
            path.write_bytes(b"garbage")
            self.cli("decode",ROOT/"examples/frame-model.json",path,ok=False)


def setUpModule():
    (ROOT/".scratch").mkdir(exist_ok=True)
