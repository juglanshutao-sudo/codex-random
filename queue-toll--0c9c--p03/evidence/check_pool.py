"""An independent available-time recurrence for the shared FIFO baseline."""
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import Ticket, simulate

checked = 0
for arrivals in ((0,0,0,0,0), (0,0,1,1,2), (1,2,3,4,5)):
    for lengths in product((1,2,5), repeat=5):
        tickets = [Ticket(a,s) for a,s in zip(arrivals,lengths)]
        ends, expected = [0,0], []
        for item in tickets:
            server = 0 if ends[0] <= ends[1] else 1
            start = max(item.arrival, ends[server])
            expected.append(start)
            ends[server] = start + item.service
        actual, _ = simulate(tickets, 'pool', 2)
        assert [v.start for v in actual] == expected
        checked += 1
print(f"{checked} pooled FIFO starts matched the independent availability recurrence.")
