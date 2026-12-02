import random
import unittest
from collections import defaultdict, deque

from clocklab import Packet, schedule, summarize
from experiment import workload


class SchedulerTests(unittest.TestCase):
    def test_crossing_window_and_late_followup(self):
        packets = [Packet(0, "a", 0, 9), Packet(1, "b", 2, 3)]
        report = summarize(schedule(packets, "drr", 2), 6)
        self.assertEqual(report["flows"]["a"]["service_bytes"], 6)
        self.assertEqual(report["flows"]["b"]["p95_queue_wait"], 7)
        self.assertEqual(report["flows"]["b"]["busy_share"], 0)

    def test_carry_and_idle_reset(self):
        packets = [Packet(0, "a", 0, 7), Packet(1, "a", 0, 7), Packet(2, "z", 0, 4),
                   Packet(3, "a", 40, 2)]
        trace = list(schedule(packets, "drr", 5))
        self.assertEqual([r.packet.ident for r in trace], [2, 0, 1, 3])
        self.assertEqual([r.credit_after_charge for r in trace], [1, 3, 1, 3])
        self.assertEqual(trace[-1].start, 40)

    def test_equal_control_and_conservation(self):
        packets = workload(0, "equal")
        policies = [list(schedule(packets, p, 1500)) for p in ("rr", "drr")]
        self.assertEqual([r.packet for r in policies[0]], [r.packet for r in policies[1]])
        self.assertCountEqual([r.packet for r in policies[1]], packets)

    def test_empty_and_invalid_inputs(self):
        self.assertEqual(summarize(schedule([], "rr", 1), 5)["busy_bytes"], 0)
        for packets in ([Packet(0, "a", 0, 0)], [Packet(0, "a", -1, 3)],
                        [Packet(1, "a", 0, 3)] * 2):
            with self.assertRaises(ValueError):
                list(schedule(packets, "drr", 1))

    def test_oversized_head(self):
        trace = list(schedule([Packet(0, "a", 0, 10**12), Packet(1, "b", 0, 10**12+1)],
                              "drr", 1))
        self.assertEqual([r.credit_after_charge for r in trace], [0, 0])

    def test_saturated_against_round_based_oracle(self):
        # Independent reference grants once per round, then drains all affordable heads.
        for seed in range(40):
            rng = random.Random(seed)
            packets = [Packet(i, str(i % 4), 0, rng.randint(1, 120)) for i in range(80)]
            q = rng.randint(1, 65)
            queues = defaultdict(deque)
            for p in packets:
                queues[p.flow].append(p)
            reference = []
            credit = defaultdict(int)
            while len(reference) < len(packets):
                for f, queue in queues.items():
                    credit[f] += q
                    while queue and queue[0].size <= credit[f]:
                        p = queue.popleft()
                        credit[f] -= p.size
                        reference.append(p)
            self.assertEqual([r.packet for r in schedule(packets, "drr", q)], reference)


if __name__ == "__main__":
    unittest.main()
