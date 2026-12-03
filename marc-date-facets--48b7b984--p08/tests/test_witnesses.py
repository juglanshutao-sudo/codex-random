"""Validate certificates against an independently enumerated year/interval model."""
from calendar import isleap
import unittest
from test_calendar import query

CODES = {'leap':'e19uu0229', 'mask':'s19u5    ', 'one':'q19631966', 'span':'d19uu1929',
         'collection':'i17651770', 'open':'c19849999', 'no-date':'nuuuuuuuu'}

class Witnesses(unittest.TestCase):
    def test_point_and_span_certificates(self):
        for lo, hi in [(1900,1900),(1925,1925),(1955,1955),(1963,1966),(1972,1972),
                       (1994,1999),(1800,2000),(2020,2020)]:
            rows, issues, _ = query(CODES, lo, hi)
            self.assertFalse(issues)
            for key, years in [('leap',[y for y in range(1900,2000) if isleap(y)]),
                               ('mask',list(range(1905,2000,10))),('one',list(range(1963,1967)))]:
                row = rows[key]
                self.assertEqual(int(row['compatible_year_count']), len(years))
                for col, subset in [('overlap_example',[y for y in years if lo <= y <= hi]),
                                    ('disjoint_example',[y for y in years if not lo <= y <= hi])]:
                    with self.subTest(key=key, lo=lo, hi=hi, column=col):
                        if subset:
                            self.assertIn(int(row[col]), subset)
                        else:
                            self.assertEqual(row[col], '')
            for key, spans in [('span',[(s,1929) for s in range(1900,1930)]),
                               ('collection',[(1765,1770)]),
                               ('open',[(1984,e) for e in range(1984,10000)])]:
                row = rows[key]
                for inside, col in [(True,'overlap_example'),(False,'disjoint_example')]:
                    witness_set = [p for p in spans if (p[0] <= hi and p[1] >= lo) == inside]
                    if witness_set:
                        self.assertIn(tuple(map(int,row[col].split('..'))), witness_set)
                    else:
                        self.assertEqual(row[col], '')
            for row in rows.values():
                pair = bool(row['overlap_example']), bool(row['disjoint_example'])
                self.assertEqual(row['verdict'], {(True,True):'possible',(True,False):'hit',
                                 (False,True):'miss',(False,False):'unknown'}[pair])
            self.assertEqual(rows['leap']['positions'], '07-10+11-14')


if __name__ == '__main__':
    unittest.main(verbosity=2)
