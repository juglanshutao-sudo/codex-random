"""V0: can tuple counts agree with expanded SQL across a lossy projection?"""
import sqlite3
from collections import Counter

left = [(12, 'red'), (12, 'red'), (12, 'blue'), (8, 'green')]
right = [(12,), (12,), (12,), (7,)]
db = sqlite3.connect(':memory:')
db.executescript('CREATE TABLE l(k INTEGER, tag TEXT); CREATE TABLE r(k INTEGER);')
db.executemany('INSERT INTO l VALUES (?,?)', left)
db.executemany('INSERT INTO r VALUES (?)', right)
expected = Counter(row for row in db.execute('SELECT l.k FROM l JOIN r ON l.k=r.k'))
actual = Counter()
for (key, tag), n in Counter(left).items():
    actual[key,] += n * right.count((key,))
actual = +actual
print('input duplicates: 2 red × 3 matches plus 1 blue × 3 matches')
print('counted projection:', sorted(actual.items()))
print('expanded SQLite:', sorted(expected.items()))
assert actual == expected == {(12,): 9}
db.execute('DELETE FROM l')
try:
    db.execute('SELECT missing FROM l')
except sqlite3.OperationalError as error:
    print('empty relation still rejects invalid column:', error)
else:
    raise AssertionError('schema checking depends on row presence')
