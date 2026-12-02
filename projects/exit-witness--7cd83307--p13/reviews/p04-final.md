# Independent P13 final retest

Reviewer /root/p04 inspected the frozen 6fb96d0d copy at /tmp/final-review/P13. Linux x86_64, CPython 3.12.14, GCC 14.2.0 (Debian 14.2.0-19), Graphviz 2.42.4. SHA-256 of exit_witness.py c08ef229213c9d24bc38140e915c933b7555fbc27f2ad913c4f1563ed995e76a; gcc_cfg.py c72d827e930d216f82b3f68d62f15afc3ef9d6002f13b558fbdf22189e7b343f.

**Decision — both V1 findings pass retest. The GCC sample and its exported explanation reproduce.**

## Recheck the two V1 findings

```sh
printf '%s\n' '{"entry":"c","blocks":{"c":["s","avoid"],"s":["t","first"],"first":["second"],"second":["t"],"avoid":["avoid"],"t":[]}}' | python3 -B exit_witness.py explain - c t
python3 -B evidence/measure_query.py /tmp/v1-review/P13/exit_witness.py
python3 -B evidence/measure_query.py exit_witness.py
python3 -B -m unittest discover -s tests -q
```

The forced path is s→first→second→t and the reported worst-case length is 3. All three edges are present and the first hit is at its last node. The other successor produced the verified self-loop avoid→avoid.

For a query from controller 0 to target 1 on 100-, 250- and 500-node chains, I wrapped all_paths_hit and recorded the target and size of each returned mapping. Each run made exactly one call with target 1 and two settled nodes, for the same one-node witness [1]. Repeating the frozen-V1 and final benchmarks produced:

| Nodes | V1 peak traced bytes | Final peak traced bytes | V1 median ms | Final median ms |
|---:|---:|---:|---:|---:|
| 100 | 263208 | 40648 | 4.373 | 0.184 |
| 250 | 1325016 | 82736 | 25.368 | 0.431 |
| 500 | 5964784 | 180696 | 101.773 | 0.833 |

Time is the median of five untraced runs; allocation peaks come from a separate tracemalloc run. Timings are machine-dependent. All seven supplied tests passed, with compiler integration executed.

## GCC extraction and semantic check

```sh
d=$(mktemp -d)
gcc -O0 -fdump-tree-cfg-graph="$d/poll.cfg" -c examples/poll.c -o "$d/poll.o"
dot -Tdot_json "$d/poll.cfg.dot" > "$d/poll.dot.json"
python3 -B gcc_cfg.py "$d/poll.dot.json" poll_register > "$d/graph.json"
cmp "$d/graph.json" examples/poll-gcc.json
python3 -B exit_witness.py explain "$d/graph.json" bb4 bb7 > "$d/why.json"
cmp "$d/why.json" evidence/why-poll.json
python3 -B exit_witness.py report "$d/graph.json"
```

Rebuilt the shipped C source at the documented flags. The freshly imported nine-block graph was byte-identical to the checked-in JSON. I compared all ten non-entry edges against the successor lists in GCC's plain text dump, independently of the DOT reader. The graph has eleven edges including its ENTRY edge. The fresh query export also matched byte-for-byte: bb5 may avoid clearing forever via bb6→bb6, and bb7 hits itself at distance zero. Comparing reported finite and maximal postdominators gave 13 finite-only pairs. A missing function name returned exit 2 and empty stdout. The importer documents its support for the tested GCC export style; these checks concern the supplied source, compiler version and flags.
