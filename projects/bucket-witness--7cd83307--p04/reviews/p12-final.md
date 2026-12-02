# P04 independent release retest

Reviewer task `/root/p12`, original V1 reproduction reviewer. Frozen `733f577b` in /tmp/final-review/P04. Linux / CPython 3.12.14. SHA-256 prefixes: model 31aafb388174, witness e3dca88139b4, comparison 662bc631a990.

**Decision: accept the release for its fixed-graph model.** Reconstructed the certificate for three copies of candidate pair (0,1) and passed it to verify_matching. The valid certificate returned True; separate mutations of the layout to [False,True,None], obstruction slots to [False,True], maximum_placed to float 2.0 and feasible to integer 0 all returned False. Empty object and None returned False without exceptions. Repeated the independent subset dynamic program from p12-v1.md with seed 904072. All 500 maximum cardinalities matched and every genuine certificate passed the strict verifier.

From the frozen directory ran these commands:

```sh
python3 -B -m unittest discover -s tests -q
python3 -B witness.py sweep --out /tmp/p12/bucket-final
python3 -B witness.py compare --out /tmp/p12/bounded-final
diff -rq evidence/followup /tmp/p12/bounded-final
cmp evidence/load-curves.csv /tmp/p12/bucket-final/load-curves.csv
cmp evidence/trials.csv /tmp/p12/bucket-final/trials.csv
cmp evidence/study.json /tmp/p12/bucket-final/study.json
python3 -B witness.py inspect examples/mixed.json --budget 1 --seed 1 > /tmp/p12/bucket-final-mixed.json
cmp evidence/mixed.json /tmp/p12/bucket-final-mixed.json
```

All 12 tests passed. All tabulated exports above and the diagnosis matched byte-for-byte. The 2560 registered rows reproduced H1 0.546875 and H2 0.484375. For the exploratory follow-up I independently inspected every common_prefix_keys cell in 512 rows and confirmed it equaled the earlier failure position plus one, or full size if neither failed. Raw primary totals give 79/128 completed by bounded BFS versus 37/128 by the walk. Read the 30 distinct order encodings and counted four feasible-prefix budget stops. Follow-up raw CSV SHA-256 97960996b8f13bda4e0dd8aca16c69ef968b473722bf1e4e15df44b3b61af24f. Same eviction cap permits different slot probe counts; neither method's result measures concurrent hash-table throughput.
