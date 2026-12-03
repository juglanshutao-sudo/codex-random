from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import allen
import cores
import proofs
from test_court import fixture, run, HERE


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.doc = fixture("audit-disagreement.json")

    def test_deletion_beyond_certificate_slice_and_model_replay(self):
        report=cores.reduce_core(self.doc,50,100)
        reduced=report["core"]
        audit=cores.check_core(self.doc,reduced)
        self.assertEqual(audit["claim_ids"],["recon-7","export-4","audit-6"])
        self.assertEqual(audit["verified_necessity"],3)
        self.assertEqual(report["reduction"]["cited_rows"],6)
        self.assertEqual(report["reduction"]["nodes"],36)
        for cid, model in reduced["necessity_witnesses"].items():
            checks=allen.replay(reduced["network"],model)["claims"]
            self.assertEqual([c["id"] for c in checks if not c["valid"]],[cid])

    def test_bounds_and_partial_minimality(self):
        self.assertEqual(cores.reduce_core(self.doc,0,100)["status"],"unknown")
        self.assertEqual(cores.reduce_core(fixture("dispatch.json"),50,100)["status"],"sat")
        cert=proofs.prove(self.doc,50)["certificate"]
        for budget in (0,1,2,3,10,35,36):
            with self.subTest(budget=budget):
                out=cores.reduce_core(self.doc,0,budget,cert)
                self.assertEqual(out["reduction"]["initial_nodes"],0)
                self.assertLessEqual(out["reduction"]["nodes"],budget)
                self.assertEqual(cores.check_core(self.doc,out["core"])["minimality"],
                                 "irreducible" if budget>=36 else "unresolved")
        partial=cores.reduce_core(self.doc,20,3)
        self.assertEqual(len(partial["core"]["necessity_witnesses"]),1)

    def test_rejects_changed_subset_and_false_necessity(self):
        core=cores.reduce_core(self.doc,50,100)["core"]
        for which in ("digest","row","model","unknown","certificate","order","id"):
            bad=deepcopy(core)
            if which=="digest":
                bad["source_sha256"]=""
            elif which=="row":
                bad["network"]["constraints"][0]["allow"]=["s"]
            elif which=="model":
                bad["necessity_witnesses"]["recon-7"]={k:[0,1] for k in self.doc["intervals"]}
            elif which=="unknown":
                bad["necessity_witnesses"].pop("audit-6")
            elif which=="certificate":
                bad["certificate"]["nodes"].pop()
            elif which=="order":
                bad["network"]["constraints"].reverse()
            else:
                bad["necessity_witnesses"]["added"]={}
            with self.subTest(which=which),self.assertRaises(ValueError):
                cores.check_core(self.doc,bad)

    def test_files_reuse_and_safe_failure(self):
        net=HERE/"examples/audit-disagreement.json"
        with tempfile.TemporaryDirectory() as tmp:
            cert=Path(tmp)/"proof.json"
            self.assertEqual(run("prove",net,"-o",cert).returncode,1)
            report=Path(tmp)/"core.json"
            self.assertEqual(run("core",net,"--proof",cert,"--budget","0","-o",report).returncode,1)
            res=run("check-core",net,report)
            self.assertEqual(res.returncode,0)
            self.assertEqual(json.loads(res.stdout)["verified_necessity"],3)
            saved=report.read_bytes()
            self.assertEqual(run("core",net,"--reduce-budget","-1","-o",report).returncode,2)
            self.assertEqual(run("check-core",HERE/"examples/closed-trap.json",report).returncode,1)
            self.assertEqual(report.read_bytes(),saved)
            before=cert.read_bytes()
            self.assertEqual(run("core",net,"--proof",cert,"-o",cert).returncode,2)
            self.assertEqual(cert.read_bytes(),before)


if __name__=="__main__":
    unittest.main()
