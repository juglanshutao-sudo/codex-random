import unittest

from timeline import Excerpt, Timeline, micros


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.timeline = Timeline(Excerpt("d", str(i), s, micros(b), micros(e))
                                 for i, (s,b,e) in enumerate([("A","10","12"), ("B","1","2"), ("A","11","13")]))

    def test_two_distinct_book_positions(self):
        matches = self.timeline.locate("A", micros("11.5"))
        self.assertEqual([x["book_us"] for x in matches], [1500000, 3500000])

    def test_half_open_endpoint(self):
        self.assertEqual(self.timeline.duration, 5000000)
        self.assertEqual(self.timeline.seek(2000000)["source"], "B")
        self.assertEqual(self.timeline.locate("A", micros("13")), [])
        with self.assertRaises(ValueError):
            self.timeline.seek(5000000)

    def test_round_trip_with_repeated_source(self):
        for t in range(0, self.timeline.duration, 99991):
            pos = self.timeline.seek(t)
            self.assertIn(pos, self.timeline.locate(pos["source"], pos["source_us"]))

    def test_normal_play_time(self):
        self.assertEqual(micros("npt=1:00:00.000001"), 3600000001)
        self.assertEqual(micros("00:01.25"), micros("1250ms"))
        self.assertEqual(micros("0.25min"), micros("15s"))
        for token in ("-1","00:60", "1e3", "5.00000001s", "NaN"):
            with self.subTest(token=token), self.assertRaises(ValueError):
                micros(token)
