# P09 Intent Lattice — independent V1 review

Reviewer `/root/p13`, author `/root/p09`, frozen tree `4c291005ffa84ffe8f01d34bfed4c9b2c361a1d4`. Used the Python CLI, CSV, emitted JSON and an independent Graphviz rendering. Read the two closure operators, NextClosure, cover extraction, parser, oracle and user guide.

```sh
python3 -B -m unittest -q
python3 -B lattice.py lattice samples/divisibility.csv
python3 -B lattice.py verify crown.csv
python3 -B lattice.py lattice crown.csv --limit 16
python3 -B lattice.py lattice crown.csv --limit 15
python3 -B lattice.py query crown.csv --if a --then b
```

Four bundled tests passed. Divisibility JSON matched the saved result with 10 concepts and 15 covers. For an independent hand-computable example, wrote a UTF-8 BOM CSV with quoted object labels and one zero in each row.

```csv
object,a,b,c,d
"节点,0",0,1,1,1
"节点,1",1,0,1,1
"节点,2",1,1,0,1
"节点,3",1,1,1,0
```

Every subset of the four labels is closed. Checked all 32 reported edges add exactly one attribute, with 16 unique nodes. Rendered the edge list using `dot -Tsvg` and independently counted the 16 SVG node groups and 32 edge groups. The small-context oracle agreed. A cap of 16 returned a full lattice; 15 exited 2 with no partial JSON. The sole counterexample from a to b was 节点,1, missing b, preserving the quoted comma.

**Revision requested for diagnostic fidelity.** Create a file with three physical lines as below, ending in a newline. Run `python3 lattice.py query bad.csv`.

```text
object,x
okay,1
"open,0
```

The CLI exits 2 with `lattice.py: error: unexpected end of data`. The input guide promises a line number or attribute for invalid input. For a large source CSV this diagnostic leaves the user searching manually. Catch `csv.Error` near the reader, including the last physical line or record start/end, and add a CLI regression. No defect found in the mathematical results in the cases checked.
