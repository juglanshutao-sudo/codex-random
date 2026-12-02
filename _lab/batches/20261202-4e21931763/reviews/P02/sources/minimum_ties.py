"""Run from the frozen P02 directory. Only import the codebook, not its solver."""
from fractions import Fraction
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from core import BOOKS


for book in BOOKS.values():
    decode = book.decode
    restricted = [Fraction(0)] * len(decode)
    unrestricted = restricted.copy()
    requires_more = 0
    for start in reversed(range(len(decode))):
        messages = [m for m in range(book.symbols) if m != decode[start]]
        restricted_sum = unrestricted_sum = Fraction(0)
        for message in messages:
            targets = [t for t in range(start + 1, len(decode))
                       if t & start == start and decode[t] == message]
            if not targets:
                continue
            cost = min((start ^ t).bit_count() for t in targets)
            cheapest = [t for t in targets if (start ^ t).bit_count() == cost]
            restricted_sum += 1 + max(restricted[t] for t in cheapest)
            best = max(unrestricted[t] for t in targets)
            unrestricted_sum += 1 + best
            requires_more += int(max(unrestricted[t] for t in cheapest) < best)
        restricted[start] = restricted_sum / len(messages)
        unrestricted[start] = unrestricted_sum / len(messages)
    print(book.name, restricted[0], unrestricted[0], requires_more)
