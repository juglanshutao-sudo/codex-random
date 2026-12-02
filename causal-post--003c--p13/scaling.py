"""Compare materialized trace and state-only restart, then count delivery work."""
import json
import tracemalloc
from engine import Broadcast
from scenario import Lab, load_scenario, restore, snapshot


class Scanning(Broadcast):
    """Reference version that searches pending messages after every release."""
    def receive(self, receiver, msg):
        node = self.nodes[receiver]
        if self.missing(node, msg):
            node.held[msg.id] = msg
            return
        while msg is not None:
            self._deliver(node, msg)
            node.held.pop(msg.id, None)
            msg = None
            for candidate in node.held.values():
                self.checks += 1
                if not self.missing(node, candidate):
                    msg = candidate
                    break


def measure(count):
    lab = Lab(['A', 'B'])
    for i in range(count):
        lab.apply({'op': 'post', 'at': 'A', 'text': str(i)}, capture=False)
    for i in range(count, 1, -1):
        lab.apply({'op': 'arrive', 'at': 'B', 'id': f'A:{i}'}, capture=False)
    saved = snapshot(lab)
    peaks = {}
    for label, operation in [('trace', lambda: load_scenario(saved['scenario'])[0]),
                             ('restart', lambda: restore(saved))]:
        tracemalloc.start()
        rebuilt = operation()
        peaks[label] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert rebuilt.state() == lab.state()
    reference = Scanning(['A','B'])
    reference.checks = 0
    messages = [reference.post('A',str(i)) for i in range(count)]
    for message in reversed(messages):
        reference.receive('B', message)
    lab.apply({'op': 'arrive', 'at': 'B', 'id': 'A:1'}, capture=False)
    assert lab.net.nodes['B'].log == reference.nodes['B'].log
    return dict(broadcasts=count, scan_readiness_checks=reference.checks,
                indexed_dependency_wakeups=lab.net.nodes['B'].wakeups,
                trace_peak_bytes=peaks['trace'], restore_peak_bytes=peaks['restart'])


if __name__ == '__main__':
    print(json.dumps([measure(n) for n in (100,200,400)], indent=2))
