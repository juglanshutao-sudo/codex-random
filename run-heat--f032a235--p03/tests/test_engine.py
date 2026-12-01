import unittest

try:
    from engine import Store
except ModuleNotFoundError:
    Store = None


class VersionVisibility(unittest.TestCase):
    def test_bottom_tombstone_survives_out_of_order_promotion(self):
        self.assertIsNotNone(Store, "versioned-store implementation required")
        db = Store(rows=2)
        for version, (key, value) in enumerate([(0, 101), (2, 202), (0, None), (4, 404)], 1):
            db.write(key, version, value)
        old, deleted = db.levels[0]
        db.merge(0, deleted, "manual")
        db.merge(1, db.levels[1][0], "manual")
        self.assertEqual(db.lookup(0)[0], (3, None))
        db.merge(0, old, "manual")
        db.merge(1, db.levels[1][0], "manual")
        self.assertIsNone(db.lookup(0)[0])
        self.assertEqual(db.lookup(2)[0], (2, 202))
        self.assertEqual(db.lookup(4)[0], (4, 404))

    def test_heat_and_uniform_ablation_have_different_choices(self):
        db = Store(rows=4)
        parent = [(k, (1, k)) for k in (0, 4, 9, 22)]
        db.install(1, parent)
        db.install(0, [(0, (2, 9)), (9, (2, 9))])
        db.install(0, [(20, (3, 9)), (22, (3, 9))])
        db.window.extend([21] * 25 + [None] * 200)
        self.assertTrue(hasattr(db, "choose"), "selector missing")
        self.assertEqual(db.choose(0)[0].lo, 20)
        db.policy = "cold"
        self.assertEqual(db.choose(0)[0].lo, 0)

    def test_paid_online_and_canonical_final_state(self):
        from random import Random
        rng = Random(17)
        for policy in ("roundrobin", "overlap", "cold", "heat"):
            db = Store(rows=3, policy=policy)
            expected = {}
            self.assertTrue(hasattr(db, "drain"), "debt settlement missing")
            for version in range(1, 701):
                key, value = rng.randrange(21), rng.choice([None, version])
                db.write(key, version, value)
                expected[key] = value
                if version % 8 == 0:
                    db.tick(128)
                    self.assertLessEqual(db.stats["online_read"], db.stats["grant"])
                for key, value in expected.items():
                    record, _ = db.lookup(key)
                    self.assertEqual(record and record[1], value)
            db.drain()
            self.assertEqual(db.levels[:2], [[], []])
            actual = {key: record[1] for run in db.levels[2] for key, record in run.data.items()}
            self.assertEqual(actual, {k: v for k, v in expected.items() if v is not None})
