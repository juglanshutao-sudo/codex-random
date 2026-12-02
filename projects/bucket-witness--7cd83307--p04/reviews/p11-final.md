# Bucket Witness release method recheck

Reviewer `/root/p11`, Linux x86_64 CPython 3.12.14, frozen `/tmp/final-review/P04` at `733f577b`. Model SHA-256 `31aafb388174c5172f656884a1645a4a3c72030fc3e9e85cb1a59370fb036b8e`, study `ce2589fe8b6b8d5567ab0eeb26e0da5985e2b0f084fe07058f4bd4a58f260c65`, comparison `662bc631a990a167c90f3c2549535ee3044626431e98fd220f153ae530f8eaf8`.

```sh
python -B witness.py sweep --trials 1 --out /tmp/p11/p04method/final-single
python -B witness.py sweep --out /tmp/p11/p04method/final-sweep
python -B witness.py compare --out /tmp/p11/p04method/final-compare
python -B -m unittest discover -s tests -q
```

**V1 findings closed.** The singleton run is marked custom_configuration. Both hypotheses return null interval and insufficient_independent_trials; the individual observed outcomes remain available. Starting from matching([(0,2)]), four independent mutations were rejected: a Boolean layout slot, Boolean maximum_placed, integer feasible and an unhashable list masquerading as a Hall key. All 12 tests passed. Reading the registered trials.csv back yielded exact byte equality with the V1 artifact.

**Bounded-search comparison checked.** I independently replayed all 512 bounded-BFS rows using seeds from the freshly generated CSV. For each insertion I separately followed the unique chain of resident alternatives from each of its two candidate buckets, stopping at an empty slot, a repeated slot or the relocation cap. I applied the shortest successful path, preferring the left candidate on equal lengths. My implementation agreed with the published BFS first failed key or completion for every row. This check uses neither model.augment nor its BFS queue. The primary condition gives 79 BFS completions versus 37 walk completions over 128 graphs, with 44 BFS-only and two walk-only successes. The paired completion difference was 0.328125 [0.2421875,0.4140625]. The order comparison covered 30 distinct permutations. Bounded-pairs CSV SHA-256 `97960996b8f13bda4e0dd8aca16c69ef968b473722bf1e4e15df44b3b61af24f`.

**Pass for this scope.** Both requested fixes held under retest. The authors align per-key relocation depth, then compare probe costs on the common prefix. This does not equate the number of slots examined per move or model concurrent hash-table throughput. Those limitations are explicit.
