"""Independent unit-grid oracle for polyphonic silence around each boundary."""
import itertools
import unittest

from windows import SilenceIndex


class WindowTests(unittest.TestCase):
    def test_every_two_voice_four_beat_pattern(self):
        for a, b in itertools.product(range(16), repeat=2):
            busy = [(a | b) & (1 << i) != 0 for i in range(4)]
            notes = [(i, i+1) for voice in (a,b) for i in range(4) if voice & (1 << i)]
            index = SilenceIndex(notes, 4)
            for boundary in range(5):
                left = right = boundary
                while left > 0 and not busy[left-1]:
                    left -= 1
                while right < 4 and not busy[right]:
                    right += 1
                self.assertEqual(index.around(boundary), (left, right), (a,b,boundary))

if __name__ == "__main__":
    unittest.main()
