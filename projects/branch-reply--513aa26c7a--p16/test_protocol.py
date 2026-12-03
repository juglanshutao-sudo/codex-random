"""An independent finite-trace check for the cyclic maintenance scenario."""
from collections import deque
import json
from pathlib import Path
import unittest

from lts import load_graph
from solve import compare
from verify import verify

MODELS = Path(__file__).resolve().parent / "examples/protocol"


def trace_product(a, b):
    """A word is executable iff its reachable subset is nonempty, including epsilon."""
    graphs = [json.loads((MODELS / name).read_text()) for name in (a, b)]
    alphabet = sorted({label for g in graphs for _, label, _ in g["transitions"]})
    root = tuple(frozenset([g["initial"]]) for g in graphs)
    reached = {root}
    queue = deque([root])
    result = []
    while queue:
        subsets = queue.popleft()
        result.append([sorted(s) for s in subsets])
        if bool(subsets[0]) != bool(subsets[1]):
            return False, result
        for action in alphabet:
            following = tuple(frozenset(t for s, label, t in g["transitions"]
                                        if s in subset and label == action)
                              for subset, g in zip(subsets, graphs))
            if following not in reached:
                reached.add(following)
                queue.append(following)
    return True, result


class ProtocolTests(unittest.TestCase):
    def test_cyclic_trace_agreement_before_and_after(self):
        for version in ("before.json", "after.json"):
            ok, states = trace_product("spec.json", version)
            self.assertTrue(ok)
            self.assertEqual(len(states), 4)

    def test_repaired_responses_close(self):
        spec = load_graph(MODELS / "spec.json")
        before = load_graph(MODELS / "before.json")
        after = load_graph(MODELS / "after.json")
        fail = compare(spec, before)
        verify(spec, before, fail)
        nodes = fail["nodes"]
        self.assertEqual(nodes[0]["round"], 2)
        diagnoses = {}
        for reply in nodes[0]["responses"]:
            child = nodes[reply["node"]]
            self.assertEqual((child["side"], child["responses"]), ("left", []))
            diagnoses[before.rows[reply["edge"]][2]] = spec.rows[child["edge"]][1]
        self.assertEqual(diagnoses, {"timer-armed":"cancel", "cancel-armed":"retry"})
        success = compare(spec, after)
        verify(spec, after, success)
        self.assertEqual(success["relation"], [[0,0],[1,1],[1,2],[2,3]])


if __name__ == "__main__":
    for name in ("before.json", "after.json"):
        equal, product = trace_product("spec.json", name)
        print(json.dumps({"implementation":name,"finite_traces_equal":equal,
                          "reachable_subset_pairs":product}, ensure_ascii=False))
