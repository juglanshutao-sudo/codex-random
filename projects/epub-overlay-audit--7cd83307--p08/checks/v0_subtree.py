"""Probe subtree boundaries for body text, including inline tails."""
from xml.etree import ElementTree as ET
import json

body = ET.fromstring('<body><p id="p">Take <em id="word">one</em> step.<span hidden="">scratch</span> Rest.</p><p>Fin.</p></body>')
runs = []
bounds = {}


def visit(node):
    start = len(runs)
    if "hidden" not in node.attrib:
        if node.text and node.text.strip():
            runs.append(node.text)
        for child in node:
            visit(child)
            if child.tail and child.tail.strip():
                runs.append(child.tail)
    if node.get("id"):
        bounds[node.get("id")] = [start, len(runs)]


visit(body)
assert runs == ["Take ", "one", " step.", " Rest.", "Fin."]
assert bounds == {"p": [0, 4], "word": [1, 2]}
print(json.dumps({"visible_runs": runs, "target_intervals": bounds, "overlap": runs[1:2], "uncovered": runs[4:]}, indent=2))
