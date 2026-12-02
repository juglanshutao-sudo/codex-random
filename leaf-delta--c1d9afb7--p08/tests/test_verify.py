import json
import unittest

import test_publication as publication


class Verify(unittest.TestCase):
    invoke = publication.Publication.invoke

    def setUp(self):
        publication.Publication.setUp(self)
        self.folder = self.tree / "馆藏"
        self.folder.mkdir()
        self.note = self.folder / '展签\n一'
        self.note.write_text("caption")
        self.link = self.tree / "索引"
        self.link.symlink_to("馆藏/展签\n一")
        seed = self.invoke("scan", self.tree, self.dest)
        self.assertEqual(seed.returncode, 0)
        self.pin = seed.stdout.strip()

    def result(self, *args, code, status):
        result = self.invoke("verify", self.dest, *args, "--json")
        self.assertEqual(result.returncode, code, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"],status)
        return data

    def test_external_reference_then_live_directory(self):
        outcome = self.result("--root", self.pin, "--tree", self.tree, code=0, status="verified")
        self.assertEqual((outcome["snapshot_root"], outcome["tree_root"]), (self.pin,self.pin))
        self.assertEqual(outcome["expected_root"], self.pin)
        self.note.write_text("another")
        changed = self.result("--root", self.pin, "--tree", self.tree, code=1, status="tree_changed")
        case = changed["first_difference"]
        self.assertEqual((case["path"],case["change"]), ('馆藏/展签\n一', "modified"))
        self.assertNotEqual(case["expected"]["sha256"], case["observed"]["sha256"])
        human = self.invoke("verify", self.dest, "--tree", self.tree)
        self.assertIn('"馆藏/展签\\n一"', human.stdout)
        self.assertNotIn("展签\n一", human.stdout)

    def test_added_missing_and_retargeted_paths(self):
        extra = self.tree / "0"
        extra.mkdir()
        change = self.result("--tree",self.tree,code=1,status="tree_changed")["first_difference"]
        self.assertEqual((change["path"],change["change"],change["observed"]["kind"]),("0","added","dir"))
        self.assertIsNone(change["expected"])
        extra.rmdir()
        self.link.unlink()
        removed = self.result("--tree",self.tree,code=1,status="tree_changed")["first_difference"]
        self.assertEqual((removed["path"],removed["change"],removed["observed"]),("索引","removed",None))
        self.link.symlink_to("../other")
        retarget = self.result("--tree",self.tree,code=1,status="tree_changed")["first_difference"]
        self.assertEqual((retarget["expected"]["target"], retarget["observed"]["target"]),
                         ("馆藏/展签\n一", "../other"))
        self.link.unlink()
        self.link.mkdir()
        changed = self.result("--tree",self.tree,code=1,status="tree_changed")["first_difference"]
        self.assertEqual(changed["change"], "type_changed")

    def test_pin_checked_before_live_io_and_damage_is_distinct(self):
        other = self.work / "other-tree"
        other.mkdir()
        other_manifest = self.work / "other.json"
        other_pin = self.invoke("scan",other,other_manifest).stdout.strip()
        self.assertNotEqual(self.pin, other_pin)
        # A different, internally valid manifest can otherwise pass all local checks.
        self.dest.write_bytes(other_manifest.read_bytes())
        outcome = self.result("--root",self.pin,"--tree",self.work/"absent",
                              code=3,status="root_mismatch")
        self.assertEqual(outcome["snapshot_root"],other_pin)
        self.assertNotIn("tree_root",outcome)
        obj=json.loads(self.dest.read_bytes())
        obj["objects"][other_pin]["entries"].append(["x","0"*64])
        self.dest.write_text(json.dumps(obj))
        self.result("--root",self.pin,code=4,status="invalid_snapshot")
        self.dest.unlink()
        self.result("--root",self.pin,code=2,status="snapshot_unreadable")

    def test_requires_an_external_check_and_valid_pin(self):
        self.result(code=2,status="invalid_request")
        self.result("--root","wrong",code=2,status="invalid_request")

    def test_changes_during_scan_and_vanished_tree(self):
        (self.tree / "z-marker").write_text("trigger after archive item")
        worker = publication.Gated("read_marker","verify",self.dest,"--tree",self.tree,"--json")
        self.addCleanup(worker.close)
        worker.wait_at_gate()
        self.path.write_text("modified after closed")
        worker.resume()
        output, errors = worker.proc.communicate(timeout=10)
        self.assertEqual(worker.proc.returncode,5,errors)
        data = json.loads(output)
        self.assertEqual(data["status"],"scan_failed")
        self.assertIn("archive item",data["detail"])
        self.assertNotIn("first_difference",data)
        self.result("--tree", self.work / "missing", code=5,status="scan_failed")
