"""Recreate the ambiguous labels and cross-check register coverage in an isolated directory."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

project = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as scratch:
    work = Path(scratch)
    relation = work / "edges.csv"
    relation.write_text("left,relation,right,source\nA,equal,B,card-2\nA,before,A = B,card-3\n")
    register = work / "master.csv"
    register.write_text('context,source\nA,s1\nB,s2\nA = B,s3\nIsolated,s4\n')
    result = work / "audit"
    cmd = [sys.executable, "-B", str(project/"strata.py"), str(relation), "--register", str(register), "--out", str(result)]
    subprocess.run(cmd, check=True)
    svg = subprocess.check_output(["dot", "-Tsvg", str(result/"matrix.dot")])
    ns = {"s":"http://www.w3.org/2000/svg"}
    labels = [n.text for n in ET.fromstring(svg).findall(".//s:g[@class='node']/s:text",ns)]
    print("Graphviz node labels", labels)
    assert len(set(labels)) == 3 and 'A = B' in labels and '"A = B"' in labels and 'Isolated' in labels
    assert (result/'register.csv').read_bytes() == register.read_bytes()
    register.write_text('context,source\nA,s1\nB,s2\nIsolated,s4\n')
    cmd[-1] = str(work/'invalid')
    run = subprocess.run(cmd,capture_output=True,text=True)
    print("Missing context:",run.returncode,run.stderr.strip(),run.stdout.strip())
    assert run.returncode != 0 and 'A = B' in run.stderr + run.stdout
    print("Independent label and register regressions passed")
