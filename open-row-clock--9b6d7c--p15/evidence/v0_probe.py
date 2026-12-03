"""Paper timings plus a one-cycle bank used to challenge the initial hypothesis."""
import json


def observe(prefer_hit):
    # ID, arrival, row. A2 arrives as A1 can begin, A3/A4 arrive later.
    arrivals = [('A0', 0, 'A'), ('B0', 1, 'B'), ('A1', 2, 'A'),
                ('A2', 3, 'A'), ('A3', 4, 'A'), ('A4', 5, 'A')]
    queue, ends, starts = [], {}, {}
    opened, active, commands = None, None, []
    for tick in range(32):
        if commands:
            commands[0][1] -= 1
            if commands[0][1] == 0:
                cmd, _ = commands.pop(0)
                if cmd == 'PRE':
                    opened = None
                if cmd == 'ACT':
                    opened = active[2]
                if cmd == 'RD':
                    ends[active[0]] = tick
                    active = None
        queue.extend(item for item in arrivals if item[1] == tick)
        if queue and active is None:
            matches = [item for item in queue if item[2] == opened]
            active = matches[0] if prefer_hit and matches else queue[0]
            queue.remove(active)
            starts[active[0]] = tick
            if opened != active[2]:
                if opened is not None:
                    commands.append(['PRE', 2])
                commands.append(['ACT', 2])
            commands.append(['RD', 1])
        if len(ends) == len(arrivals):
            return {'B0_start': starts['B0'], 'finish': tick, 'completion': ends}
    raise RuntimeError('Bank did not drain')


if __name__ == '__main__':
    fifo, hits = observe(False), observe(True)
    assert (fifo['B0_start'], fifo['finish']) == (3, 16)
    assert (hits['B0_start'], hits['finish']) == (7, 12)
    print(json.dumps({'fifo': fifo, 'hit_first': hits}, indent=2))
