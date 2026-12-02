from functools import lru_cache
from itertools import product
import unittest

from posting import pack_fill, read_fill
from sensitivity import shortest_packets


def independent_minimum(buf):
    """Enumerate every possible first packet, then solve each suffix once."""
    @lru_cache(None)
    def best(i):
        if i == len(buf):
            return 0
        costs = []
        for j in range(i + 1, min(i + 128, len(buf)) + 1):
            costs.append(1 + (j - i) + best(j))
            if j - i <= 64 and buf[i] in (0, 255) and all(b == buf[i] for b in buf[i:j]):
                costs.append(1 + best(j))
        return min(costs)
    return best(0)


class OptimalPacketTests(unittest.TestCase):
    def test_short_buffers_exhaustive(self):
        for n in range(7):
            for symbols in product((0, 85, 255), repeat=n):
                buf = bytes(symbols)
                stream = shortest_packets(buf)
                self.assertEqual(len(stream), independent_minimum(buf))
                expected = [i for i in range(n * 8) if buf[i // 8] & (1 << (i % 8))]
                self.assertEqual(read_fill(stream, 0, len(stream), 0, n * 8, 0)[0], expected)

    def test_packet_length_limits(self):
        for b, kinds in [(0, 64), (255, 64), (85, 128)]:
            for n in (kinds - 1, kinds, kinds + 1, 2 * kinds):
                buf = bytes([b]) * n
                size = (n + kinds - 1) // kinds + (n if b == 85 else 0)
                self.assertEqual(len(shortest_packets(buf)), size)
                self.assertLessEqual(size, len(pack_fill(buf)))


if __name__ == "__main__":
    unittest.main()
