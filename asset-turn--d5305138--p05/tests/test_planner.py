import itertools
import unittest
from counter import Counter, label, minute

BASE = minute('2030-01-01T08:00Z')


def t(offset):
    return label(BASE + offset)


class EarliestOracle(unittest.TestCase):
    def test_exhaustive_minute_sets(self):
        # The independent physical oracle materializes occupied minutes, both
        # including the existing job's cleaning and our own post-use cleaning.
        for a, b, ca, cb, duration in itertools.product(range(4), range(4), range(3), range(3), range(1,4)):
            desk = Counter()
            desk.apply(t(0),'asset',dict(serial='A',clean=ca))
            desk.apply(t(0),'asset',dict(serial='B',clean=cb))
            desk.apply(t(0),'kit',dict(name='K',items=['A','B']))
            busy = {}
            for serial, start, clean in [('A',a,ca),('B',b,cb)]:
                desk.apply(t(0),'reserve',dict(key=serial,person='X',target=serial,start=t(start),end=t(start+1)))
                busy[serial] = set(range(start,start+1+clean))
            wanted = {s for s in range(9-duration) if all(
                set(range(s,s+duration+c)).isdisjoint(busy[item]) for item,c in [('A',ca),('B',cb)])}
            result = desk.find_slot('K',duration,t(0),t(8))
            actual = {i for span in result['start_ranges'] for i in range(
                minute(span['first'])-BASE,minute(span['last'])-BASE+1)}
            self.assertEqual(actual,wanted,(a,b,ca,cb,duration))
            expected = dict(start=t(min(wanted)),end=t(min(wanted)+duration)) if wanted else None
            self.assertEqual(result['earliest'],expected)

    def test_multiple_bookings_per_member(self):
        import random
        rng = random.Random(20320405)
        for _ in range(160):
            desk = Counter()
            busy, cleaning = {}, {}
            for member in 'ABC':
                clean = rng.randrange(4)
                desk.apply(t(0),'asset',dict(serial=member,clean=clean))
                cleaning[member] = clean
                busy[member] = set()
                cursor = rng.randrange(4)
                for number in range(3):
                    use = rng.randrange(1,5)
                    desk.apply(t(0),'reserve',dict(key=member+str(number),person='X',target=member,
                                                  start=t(cursor),end=t(cursor+use)))
                    busy[member].update(range(cursor,cursor+use+clean))
                    cursor += use + clean + rng.randrange(1,6)
            desk.apply(t(0),'kit',dict(name='ALL',items=list('ABC')))
            duration = rng.randrange(1,7)
            wanted = [s for s in range(41-duration) if all(
                busy[m].isdisjoint(range(s,s+duration+cleaning[m])) for m in 'ABC')]
            result = desk.find_slot('ALL',duration,t(0),t(40))
            got = [s for r in result['start_ranges'] for s in range(
                minute(r['first'])-BASE,minute(r['last'])-BASE+1)]
            self.assertEqual(got,wanted)
            self.assertEqual(result['earliest']['start'] if got else None,t(wanted[0]) if wanted else None)
