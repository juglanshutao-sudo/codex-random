import io
import unittest
from clock_model import reconstruct
from pgn_reader import read_games


class ResidualTest(unittest.TestCase):
    def game(self, white_notes):
        events = '1. e4 '+white_notes[0]+' e5 2. Nf3 '+white_notes[1]+' Nc6 3. Bb5 '+white_notes[2]+' *'
        return next(read_games(io.StringIO('[TimeControl "60+2"]\n\n'+events)))

    def test_only_unknown_and_no_guess_for_two_unknown(self):
        for notes, expected in [
            (['{[%emt 0:00:02]}','{[%emt 0:00:04]}','{[%clk 0:00:51]}'], '9'),
            (['','{[%emt 0:00:04]}','{[%clk 0:00:51]}'], None),
            (['{[%emt 0:00:20]}','{[%emt 0:00:04]}','{[%clk 0:00:51]}'], None),
        ]:
            with self.subTest(notes=notes):
                game = self.game(notes)
                self.assertIsNone(reconstruct(game)['rows'][4]['elapsed_s'])
                result = reconstruct(game, resolve_residual=True)['rows'][4]
                self.assertEqual(result['elapsed_s'], expected)
                if expected:
                    self.assertEqual(result['basis'], 'interval_residual')
