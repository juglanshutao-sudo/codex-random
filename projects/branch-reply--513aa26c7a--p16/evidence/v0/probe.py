"""V0 prototype for the two acyclic example graphs. Run from the project root."""
import json
from pathlib import Path

def load(name):
    return json.loads(Path(f"examples/{name}.json").read_text())

def moves(graph, state):
    return [(a, t) for s, a, t in graph["transitions"] if s == state]

def traces(graph, state):
    words = {()}
    for action, nxt in moves(graph, state):
        words.update((action,) + tail for tail in traces(graph, nxt))
    return words

left, right = load("late"), load("early")
left_words = traces(left, "start")
right_words = traces(right, "start")
assert left_words == right_words
response_rows = []
for action, target in moves(right, "start"):
    if action == "a":
        missing = set(a for a, t in moves(left, "both")) - set(a for a, t in moves(right, target))
        assert missing
        response_rows.append([target, sorted(missing)])
assert len(response_rows) == 2
print(json.dumps({"equal_traces": sorted(left_words), "attack": ["start", "a", "both"],
                  "all_responses_and_missing_actions": response_rows}, indent=2))
