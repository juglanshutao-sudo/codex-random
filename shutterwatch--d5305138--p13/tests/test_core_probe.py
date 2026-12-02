"""Restored original V0 known-answer probe, executed again after recovery."""
import inspect
import unittest
from shutterwatch.perception import line_of_sight, sound_field
from shutterwatch.ai import decide

class CoreProbe(unittest.TestCase):
    def test_closed_door_absorbs_sound(self):
        grid=["#######","#.....#","#######"]
        self.assertGreater(sound_field(grid,{"3,1":{"open":True}},(1,1),10).get((4,1),0),0)
        self.assertEqual(sound_field(grid,{"3,1":{"open":False}},(1,1),10).get((4,1),0),0)

    def test_no_diagonal_corner_peeking(self):
        grid=["#####","#.#.#","#...#","#####"]
        self.assertFalse(line_of_sight(grid,{},(1,1),(3,2)))
        self.assertTrue(line_of_sight(grid,{},(1,2),(3,2)))

    def test_ai_api_has_no_player_or_session(self):
        self.assertEqual(list(inspect.signature(decide).parameters),["guard","observation","navigation","tick"])

if __name__=="__main__":unittest.main()
