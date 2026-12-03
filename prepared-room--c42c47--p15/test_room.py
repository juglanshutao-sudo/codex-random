import unittest
from pathlib import Path


class PreparedRoomTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(Path(__file__).with_name("model.py").is_file(), "缺少可执行协议")
        from model import Room, Invalid
        self.room = Room("TX9", ["A", "B"])
        self.invalid = Invalid

    def do(self, *events):
        for event in events:
            self.room.step(event)

    def prepare(self, who):
        self.do("request " + who, f"deliver C {who} PREPARE", f"vote {who} YES")

    def test_refuse_early_vote_and_commit(self):
        with self.assertRaises(self.invalid):
            self.do("ballot A")
        with self.assertRaises(self.invalid):
            self.do("decide")

    def test_prepared_timeout_and_crash(self):
        self.prepare("A")
        self.do("timeout A", "crash A", "restart A", "query A")
        self.assertEqual(["PREPARED"], self.room.nodes["A"].log)
        self.assertIn(("TX9", "A", "C", "QUERY"), self.room.net)

    def test_before_prepare_crash(self):
        self.do("request A", "deliver C A PREPARE", "crash A", "restart A", "ballot A")
        self.assertEqual(["ABORT"], self.room.nodes["A"].log)
        self.assertIn(("TX9", "A", "C", "NO"), self.room.net)

    def test_commit_after_all_durable_yes_and_partial_broadcast(self):
        for who in ["A", "B"]:
            self.prepare(who)
            self.do(f"ballot {who}", f"deliver {who} C YES")
        self.do("decide", "tell A", "deliver C A COMMIT", "apply A", "crash C")
        self.assertEqual(["PREPARED"], self.room.nodes["B"].log)
        self.do("restart C", "query B", "deliver B C QUERY", "tell B", "tell B",
                "deliver C B COMMIT", "apply B", "deliver C B COMMIT")
        self.assertEqual(["PREPARED","COMMIT"], self.room.nodes["B"].log)

    def test_decision_in_memory_closes_voting(self):
        self.do("request A","deliver C A PREPARE","timeout C","tell A","deliver C A ABORT")
        with self.assertRaises(self.invalid):
            self.do("vote A YES")
        self.do("apply A")
        self.assertEqual(["ABORT"], self.room.nodes["A"].log)

    def test_old_transaction_cannot_apply(self):
        self.prepare("A")
        self.do("old TX8 C A ABORT", "deliver C A ABORT TX8")
        with self.assertRaises(self.invalid):
            self.do("apply A")
        self.assertEqual(["PREPARED"], self.room.nodes["A"].log)

    def test_unknown_member_and_empty_transactions(self):
        from model import Room
        for tx, members in [("", ["A","B"]),("x",["A","A"]),("x",["C","A"])]:
            with self.assertRaises(self.invalid):
                Room(tx, members)
