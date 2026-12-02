import copy
import itertools
import json
import random
import unittest

from folio import Invalid, Replica


def packet(replica, ops):
    return dict(replica.export(), ops=ops)


def signature(replica):
    return replica.text, replica.visible_ids(), replica.receipt(), replica.pending(), replica.export()


def draft():
    a = Replica("letters", "lin")
    a.insert(0, "甲乙")
    b = a.fork("mei")
    c = a.fork("reviewer")
    seed = a.export()
    for replica, ch in ((a, "林"), (b, "梅")):
        replica.insert(1, ch)
        replica.delete(2, 1)
    return a, b, c, seed


class SequenceTests(unittest.TestCase):
    def test_actor_prefix_and_legacy_receipt(self):
        origin=Replica('draft','seed')
        origin.insert(0,'S')
        left,right=(origin.fork('writer') for _ in range(2))
        left.insert(1,'X')
        right.insert(1,'Y')
        for a,b in ((left,right),(right,left)):
            with self.assertRaisesRegex(Invalid,'writer/1'):
                a.export(b.receipt())
        receipt=dict(format='replica-folio/vector-v1',doc='draft',version={'seed':1})
        self.assertEqual(len(left.export(receipt)['ops']),1)
        self.assertEqual(left.receipt(),Replica.restore(left.snapshot()).receipt())

    def test_local_array_oracle(self):
        rng = random.Random(419)
        for actor in ("a", "b", "z"):
            a = Replica("array", actor)
            plain = []
            for _ in range(400):
                start = rng.randrange(len(plain) + 1)
                if rng.randrange(2) and start < len(plain):
                    count = rng.randrange(len(plain) - start + 1)
                    a.delete(start, count)
                    del plain[start:start + count]
                else:
                    added = rng.choice(["", "甲a", "e\u0301", "🦦", "\r\n", "\u0000"])
                    a.insert(start, added)
                    plain[start:start] = added
                self.assertEqual(a.text, "".join(plain))
                self.assertEqual(len(set(a.visible_ids())), len(plain))

    def test_all_orders(self):
        a, b, observer, _ = draft()
        observer.receive(a.export())
        observer.receive(b.export())
        expected = signature(observer)
        self.assertEqual(observer.text, "甲梅林")
        all_ops = observer.export()["ops"]
        self.assertEqual(len(all_ops), 6)
        for perm in itertools.permutations(all_ops):
            dest = Replica(a.doc, "receiver")
            for op in (*perm, perm[-1]):
                dest.receive(packet(dest, [op]))
            self.assertEqual(signature(dest), expected)

    def test_three_writing_actors_all_orders(self):
        peers = [Replica("three", a) for a in ("ash", "birch", "cedar")]
        for replica, word in zip(peers, ["AB", "CD", "EF"]):
            replica.insert(0, word)
        ops = sum((r.export()["ops"] for r in peers), [])
        for order in itertools.permutations(ops):
            target = Replica("three", "check")
            target.receive(packet(target, list(order)))
            self.assertEqual(target.text, "EFCDAB")
            self.assertEqual(target.receipt()["version"], {"ash": 2, "birch": 2, "cedar": 2})

    def test_sparse_delete_restart_and_deleted_anchor(self):
        a = Replica("letter", "a")
        a.insert(0, "雪")
        b = a.fork("b")
        a.delete(0)
        b.insert(1, "🦦")
        c = Replica(a.doc, "c")
        erase = a.export()["ops"][1]
        c.receive(packet(a, [erase, erase]))
        self.assertEqual(c.receipt()["version"], {})
        self.assertEqual(c.pending(), [{"id": ["a", 2], "waiting_for": [["a", 1]]}])
        c = Replica.restore(json.loads(json.dumps(c.snapshot())))
        self.assertEqual(c.export(), packet(a, [erase]))
        c.receive(b.export(c.receipt()))
        self.assertEqual(c.text, "🦦")
        self.assertEqual([cut for _, _, cut in c.nodes()], [True, False])
        self.assertFalse(c.pending())
        self.assertEqual(a.export(c.receipt())["ops"], [])

    def test_three_peers_with_intermittent_exchange(self):
        for seed in (161, 882, 12019):
            rng = random.Random(seed)
            peers = [Replica("offline", actor) for actor in ["ada", "bo", "cy"]]
            for _ in range(100):
                peer = rng.choice(peers)
                at = rng.randint(0, len(peer.text))
                if at < len(peer.text) and rng.randrange(3) == 0:
                    peer.delete(at)
                else:
                    peer.insert(at, rng.choice("ABC🧵海"))
                if rng.randrange(5) == 0:
                    donor, receiver = rng.sample(peers, 2)
                    receiver.receive(donor.export(receiver.receipt()))
            packets = [p.export() for p in peers]
            ref = Replica("offline", "witness")
            for part in packets:
                ref.receive(part)
            for p in peers:
                operations = sum((part["ops"] for part in packets), [])
                rng.shuffle(operations)
                for i in range(0, len(operations), 13):
                    p.receive(packet(p, operations[i:i+13]))
                self.assertEqual(signature(p), signature(ref))
                self.assertEqual(signature(Replica.restore(p.snapshot())), signature(ref))

    def test_empty_bad_local_edit_and_actor(self):
        a = Replica("empty", "lin")
        a.insert(0, "")
        a.delete(0, 0)
        for method, args in [(a.insert, (1, "Z")), (a.insert, (-1, "x")),
                             (a.insert, (0, "a\ud800")), (a.delete, (0, 1)),
                             (a.delete, (True, 0)), (a.fork, ("lin",))]:
            with self.assertRaises(Invalid):
                method(*args)
        self.assertEqual(a.export()["ops"], [])
        a.insert(0, "a")
        b = a.fork("b")
        b.insert(1, "b")
        old = Replica("empty", "lin")
        old.receive(b.export(a.receipt()))
        with self.assertRaises(Invalid):
            old.insert(0, "stale")
        old.receive(a.export())
        old.insert(2, "c")
        self.assertEqual(old.text, "abc")

    def test_atomic_malformed_and_conflicting_logs(self):
        a = Replica("one", "alice")
        a.insert(0, "X")
        b = a.fork("bob")
        b.insert(1, "Y")
        b.delete(0)
        good = b.export()
        expected = signature(a)
        bad_ops = [dict(good["ops"][0], char="Z"), dict(good["ops"][1], char="\ud800"),
                   dict(good["ops"][2], id=["bob", True]), dict(good["ops"][0], char="xy"),
                   dict(good["ops"][2], deps={}), dict(good["ops"][2], extra=5),
                   dict(good["ops"][2], id=["bob", 3], deps={"bob": 2}, target=["bob", 2])]
        for broken in bad_ops:
            with self.assertRaises(Invalid):
                a.receive(packet(a, good["ops"] + [broken]))
            self.assertEqual(signature(a), expected)
        cyclic = [dict(good["ops"][0], id=[x, 1], deps={y: 1}) for x,y in [("a","b"),("b","a")]]
        for raw in (packet(a, cyclic), dict(good, doc="other"), dict(good, format="v0"),
                    dict(good, ops={}), {}):
            with self.assertRaises(Invalid):
                a.receive(raw)
            self.assertEqual(signature(a), expected)
        with self.assertRaises(Invalid):
            a.export(dict(a.receipt(), doc="other"))
        copy1 = copy.deepcopy(good)
        a.receive(copy1)
        copy1["ops"][0]["char"] = "Z"
        self.assertEqual(a.text, "Y")
