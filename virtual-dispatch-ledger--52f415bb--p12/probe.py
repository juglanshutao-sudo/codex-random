"""Independent runtime oracle. The fixture classes and registrations are authored here."""
import abc
import csv
import functools
import itertools
import sys


def oracle(left, right, reverse, direct):
    class Left(metaclass=abc.ABCMeta):
        pass

    class Right(metaclass=abc.ABCMeta):
        pass

    class Ticket:
        pass

    @functools.singledispatch
    def process(ticket):
        return 'default'

    def from_left(ticket):
        return 'Left'

    def from_right(ticket):
        return 'Right'

    def from_direct(ticket):
        return 'Ticket'

    # Warm the default cache before changing either registration table.
    assert process(Ticket()) == 'default'
    pairs = [(Left, from_left), (Right, from_right)]
    for key, fn in reversed(pairs) if reverse else pairs:
        process.register(key, fn)
    assert process(Ticket()) == 'default'
    if left:
        Left.register(Ticket)
    if right:
        Right.register(Ticket)
    if direct:
        process.register(Ticket, from_direct)
    try:
        return process(Ticket())
    except RuntimeError as exc:
        if not str(exc).startswith('Ambiguous dispatch:'):
            raise
        return 'ambiguous'


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('left', 'right', 'reverse', 'direct', 'outcome'))
    for bits in itertools.product((0, 1), repeat=4):
        writer.writerow((*bits, oracle(*bits)))
