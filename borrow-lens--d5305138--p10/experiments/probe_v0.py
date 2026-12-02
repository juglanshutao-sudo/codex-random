"""Frozen, intentionally inadequate lexical baseline; not production code.

Run directly. Its known-answer NLL test must fail; preserve the output.
"""
import unittest


def lexical_baseline(operations):
    active = []
    for operation in operations:
        if operation == "shared":
            active.append("shared")
        elif operation == "exclusive" and active:
            return "borrow_conflict"
        # A lexical-only baseline cannot learn that this was the last use.
    return None


class LastUseProbe(unittest.TestCase):
    def test_known_answer_last_use_releases_shared_borrow(self):
        self.assertIsNone(lexical_baseline(["shared", "use_shared", "exclusive"]),
                          "NLL must accept a mutable borrow after the last shared use")


if __name__ == "__main__":
    unittest.main(verbosity=2)
