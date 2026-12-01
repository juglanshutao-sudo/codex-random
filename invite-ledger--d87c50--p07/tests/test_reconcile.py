import itertools
import unittest

import ledger


def note(method, seq, stamp, summary, source, rid=None):
    return ledger.Record('a@calendar.test', rid, 'mailto:host@example.test', seq, stamp,
                         method, ('SUMMARY:' + summary,), summary, source)


class RevisionTests(unittest.TestCase):
    early = '20261201T080000Z'
    late = '20261201T120000Z'
    instance = ('UTC', '20261202T100000Z')

    def test_cancel_arriving_first_and_all_orders(self):
        cancel = note('CANCEL', 10, self.early, 'Closed', 'cancel')
        stale = note('REQUEST', 2, self.late, 'Opening', 'stale')
        newer = note('REQUEST', 11, self.early, 'Reopened', 'new')
        for order in itertools.permutations([cancel, stale, stale]):
            row, = ledger.reconcile(order)
            self.assertEqual((row['decision'], row['sequence']), ('cancelled', 10))
            self.assertEqual(len(row['history']), 2)
        for order in itertools.permutations([cancel, stale, newer]):
            row, = ledger.reconcile(order)
            self.assertEqual((row['decision'], row['summary']), ('active', 'Reopened'))

    def test_stamp_breaks_sequence_tie_and_equal_rank_preserves_conflict(self):
        a = note('REQUEST', 1, self.early, 'Start', 'old')
        b = note('REQUEST', 1, self.late, 'West', 'west')
        c = note('REQUEST', 1, self.late, 'East', 'east')
        self.assertEqual(ledger.reconcile([b, a])[0]['summary'], 'West')
        first = ledger.reconcile([a, b, c])
        for order in itertools.permutations([a, b, c, c]):
            self.assertEqual(first, ledger.reconcile(order))
        row, = first
        self.assertEqual(row['decision'], 'conflict')
        self.assertIsNone(row['summary'])
        self.assertEqual({v['summary'] for v in row['history'][0]['variants']}, {'West', 'East'})

    def test_instance_cancel_does_not_cancel_master(self):
        master = note('REQUEST', 2, self.early, 'Classes', 'master')
        skip = note('CANCEL', 3, self.late, 'Skip', 'skip', self.instance)
        rows = ledger.reconcile([skip, master])
        self.assertEqual([r['decision'] for r in rows], ['active', 'cancelled'])
        self.assertEqual(rows[1]['recurrence_id'], {'type': 'UTC', 'value': self.instance[1]})

    def test_whole_cancel_suppresses_exception_until_fresh_instance(self):
        override = note('REQUEST', 2, self.early, 'One move', 'move', self.instance)
        close = note('CANCEL', 3, self.late, 'Closed', 'cancel')
        opened = note('REQUEST', 4, self.early, 'New run', 'new')
        self.assertEqual(ledger.reconcile([override, close])[1]['decision'], 'cancelled-by-series')
        self.assertEqual(ledger.reconcile([opened, close, override])[1]['decision'], 'inherits-master')
        fresh = note('REQUEST', 5, self.late, 'Fresh move', 'fresh', self.instance)
        self.assertEqual(ledger.reconcile([opened, close, override, fresh])[1]['decision'], 'active')


if __name__ == '__main__':
    unittest.main()
