import unittest
from game import duel, replay, evaluate, read_log, write_log, winning_paths
from roster import BILLS
from tempfile import TemporaryDirectory
from pathlib import Path
from oracle import count_trees

class GameTest(unittest.TestCase):
    def test_winner_changes_voice(self):
        board = [('A', False), ('B', False), ('C', False)]
        after, event = duel(board, 'AB')
        self.assertEqual(after, [('B', True), ('C', False)])
        self.assertEqual(event['winner'], 'B')
        after, event = duel(after, 'BC')
        self.assertEqual(after, [('B', True)])
        self.assertEqual(event['voices'], 'DD')

    def test_illegal_moves(self):
        for m in ['AC','BA','XX','ABC','']:
            with self.assertRaises(ValueError):
                replay('ABCDE', [m])

    def test_reference_program(self):
        performance = evaluate('ABCDEFGH', 'C', 'FH', 'AB EF FG FH DH CD BC'.split())
        self.assertEqual(performance['result'], 'win')
        self.assertTrue(performance['duet_met'])
        self.assertEqual(evaluate('ABCDE', 'A', None, ['AB'])['result'],'in_progress')

    def test_oracle_ablation(self):
        self.assertEqual(count_trees('ABCDEFGH','C','FH'),(1,429))
        self.assertEqual(count_trees('ABCDEFGH','C','FH',False),(0,429))
        self.assertEqual(count_trees('ABCDE','A',None),(9,14))

    def test_correct_solo_without_duet_loses(self):
        state = evaluate('ABCDEFGH','C','FH','AB DE EF GH EG CG BC'.split())
        self.assertEqual(state['board'], [('C',True)])
        self.assertFalse(state['duet_met'])
        self.assertEqual(state['result'], 'loss')

    def test_save_reopen_and_reject_corrupted_log(self):
        with TemporaryDirectory() as temp:
            path=Path(temp)/'progress.json'
            write_log(path,'01',['BC'])
            self.assertEqual(read_log(path),('01',['BC']))
            path.write_text('{"format":"encore-line/1","bill":"01","moves":["AC"]}')
            with self.assertRaises(ValueError):
                read_log(path)

    def test_hint_matches_current_prefix(self):
        path=next(winning_paths(BILLS['01'],['BC']))
        self.assertEqual(evaluate('ABCDE','A',None,['BC',*path])['result'],'win')
        self.assertFalse(list(winning_paths(BILLS['01'],['AB'])))

if __name__ == '__main__':
    unittest.main()
