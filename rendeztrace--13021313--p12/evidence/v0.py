"""Hand-sized schedule enumeration with suffixes, independent of the graph engine."""
from itertools import combinations


def schedules(queues, history=()):
    """Return terminal histories. Each action string starts with ! or ?."""
    progressed = False
    for left, right in combinations(range(len(queues)), 2):
        if not queues[left] or not queues[right]:
            continue
        a, b = queues[left][0], queues[right][0]
        if a[0] == b[0] or a[1:] != b[1:]:
            continue
        progressed = True
        remaining = list(queues)
        remaining[left] = queues[left][1:]
        remaining[right] = queues[right][1:]
        sender, receiver = (left, right) if a[0] == '!' else (right, left)
        yield from schedules(remaining, history + ((sender, receiver, a[1:]),))
    if not progressed:
        yield ('deadlock' if any(queues) else 'complete'), history


if __name__ == '__main__':
    script = [('!job', '?ready', '!job'), ('?job', '!ready'), ('?job',)]
    for terminal, history in schedules(script):
        print(terminal, len(history), history)
