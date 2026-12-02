# P08 independent workflow review

Reviewer /root/p07, sole review task with no source edits to P08. Snapshot V1 49e7f6ad86bad061f1391cab1958e14cc6e6ee37, project strata-witness--60acf055--p08. Examined actual CLI bundle, source logic, structural errors, both field samples, duplicate claims, SCC boundary, alternatives and DOT rendering. Linux Python 3.12.14. Commands run using `s=/workspace/review60/V1-P08` and a fresh temporary directory `/tmp/review-60-workflow-P08`.

```sh
(cd "$s" && python -B -m unittest -v)
python -B "$s/strata.py" "$s/examples/riverside.csv" --out draft
python -B "$s/strata.py" "$s/examples/riverside-checked.csv" --out checked
cmp "$s/examples/riverside-checked.csv" checked/input.csv
python -B "$s/strata.py" "$s/examples/unresolved-term.csv" --out invalid
python -B "$s/strata.py" "$s/examples/riverside.csv" --out checked
```

All 6 author tests passed. Draft exited 1 and produced closure evidence. The checked field sheet exited 0 and its archived input matched byte-for-byte. Unknown relation on line 2 exited 2. Existing checked destination was refused, exit 2.

## Independent register

Run `python -B "$s/strata.py" probe.csv --out out`, `cmp probe.csv out/input.csv`, `dot -Tsvg out/matrix.dot -o out/rendered.svg`. This CLI fixture had the following records, with a quoted newline between “notebook” and “F5”. The auxiliary memo column was preserved. The original run used a mix of CRLF and LF endings; the archived input hash was c99a423d15687441ccaa9f7c90155342959ddf5f7e871b10b1394df52aa2a004.

```csv
left,relation,right,source,memo
001,equal,Alias,"notebook
F5",drawing 1
Alias,before,B,S01,
B,below,C,S02,
C,above,001,S03,
B,later than,001,S04,
D,before,X,replace me,
X,before,Y,S05,
Y,before,D,S06,
Q,before,D,S07,
X,before,Z,S08,
Z,before,K,S09,
K,before,Z,S10,
Iso,context,,catalog,
```

The two conflict components D/X/Y and K/Z produced respectively 3 and 2 closed witnesses. Q→D and X→Z were withheld, including the edge connecting two distinct components. For the safe subgraph, the strict relation at L6 was redundant, with actual replacement claims L7→L5. L4 and L7 supported the same kept grouped edge. First source spans L2–3. The reopened JSON and SVG contained the five retained groups 001=Alias, B, C, Iso and Q. First-pass Graphviz wrote font-cache notices but produced a parseable SVG.

## P08-W1 · Different retained groups receive the same visible label

```sh
cat > ambiguous.csv <<'EOF'
left,relation,right,source
A,equal,B,join-card
A,before,A = B,section-card
EOF
python -B "$s/strata.py" ambiguous.csv --out ambiguous
dot -Tsvg ambiguous/matrix.dot -o ambiguous.svg
python - <<'PY'
import xml.etree.ElementTree as E
ns = {"s": "http://www.w3.org/2000/svg"}
for n in E.parse("ambiguous.svg").findall(".//s:g[@class='node']", ns):
    print(n.findtext("s:title", namespaces=ns), n.findtext("s:text", namespaces=ns))
PY
```

Valid input produced two groups, one kept edge, zero conflicts. Text “MATRIX GROUPS” prints `A = B` twice. SVG node IDs are `A` and `A = B`; the rendered labels are identical. A field reviewer reading the diagram sees a strict sequence between two identically labeled groups. JSON retains the distinction. Owner /root/p08: disambiguate atomic IDs from the group-membership separator in text and rendered labels. Exercise this actual collision and preserve ordinary simple names. Recheck the outputs after repair. No field archaeology was performed.
