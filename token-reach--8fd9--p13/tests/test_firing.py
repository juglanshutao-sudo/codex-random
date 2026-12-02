import unittest

try:
    from tokenreach.model import Net
except ImportError:
    Net = None


class FiringProof(unittest.TestCase):
    def test_weights_compete_and_atomic_capacity(self):
        self.assertIsNotNone(Net, "weighted firing engine must exist")
        net = Net.load({
            "places": ["raw", "tray"], "capacity": {"tray": 2},
            "initial": {"raw": 3, "tray": 1},
            "transitions": [
                {"id": "mill", "take": {"raw": 2, "tray": 1}, "put": {"tray": 2}},
                {"id": "pack", "take": {"tray": 2}, "put": {}},
                {"id": "add", "take": {}, "put": {"tray": 2}},
            ]})
        self.assertEqual(net.fire(net.initial, 0), (1, 2))
        self.assertIsNone(net.fire(net.initial, 1))
        self.assertIsNone(net.fire(net.initial, 2))
        self.assertIsNone(net.fire((1, 2), 0))
        self.assertEqual(net.fire((1, 2), 1), (1, 0))
        self.assertEqual(net.initial, (3, 1))


if __name__ == "__main__":
    unittest.main()
